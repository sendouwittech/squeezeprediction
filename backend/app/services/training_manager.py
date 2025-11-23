"""Training job management with progress tracking"""
import asyncio
import uuid
from typing import Dict, List, Optional
from datetime import datetime
from pathlib import Path
import joblib
import pandas as pd
import numpy as np
from xgboost import XGBClassifier
from sklearn.metrics import classification_report, roc_auc_score

from app.config import settings
from app.services import data_fetch, labeling, scoring

# Global training job tracker
_training_jobs: Dict[str, Dict] = {}


async def start_training_job(
    reference_tickers: List[str],
    target_ticker: Optional[str],
    start_date: datetime,
    end_date: datetime,
    model_name: Optional[str] = None
) -> str:
    """
    Start a new training job in the background

    Returns job_id for tracking
    """
    job_id = str(uuid.uuid4())

    if model_name is None:
        model_name = f"model_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

    # Initialize job status
    _training_jobs[job_id] = {
        'job_id': job_id,
        'status': 'initializing',
        'progress': 0,
        'stage': 'starting',
        'model_name': model_name,
        'reference_tickers': reference_tickers,
        'target_ticker': target_ticker,
        'start_time': datetime.now().isoformat(),
        'metrics': {},
        'error': None
    }

    # Start training in background
    asyncio.create_task(_run_training_job(
        job_id, reference_tickers, target_ticker, start_date, end_date, model_name
    ))

    return job_id


async def _run_training_job(
    job_id: str,
    reference_tickers: List[str],
    target_ticker: Optional[str],
    start_date: datetime,
    end_date: datetime,
    model_name: str
):
    """Execute training job with progress updates"""

    try:
        # Stage 1: Data Collection
        _update_job(job_id, 'running', 10, 'Collecting historical data')

        ticker_events = []
        total_tickers = len(reference_tickers)

        for i, ticker in enumerate(reference_tickers):
            _update_job(
                job_id,
                'running',
                10 + int(30 * (i / total_tickers)),
                f'Fetching data for {ticker} ({i+1}/{total_tickers})'
            )

            try:
                # Generate weekly samples for this ticker
                candidates = labeling.generate_training_candidates(
                    tickers=[ticker],
                    start_date=start_date,
                    end_date=end_date,
                    sample_frequency='W'
                )

                for candidate in candidates[:10]:  # Limit samples per ticker
                    ohlcv = await data_fetch.get_daily_ohlcv_yf(ticker)
                    stats = await data_fetch.get_stats_yf(ticker)

                    if ohlcv is not None and stats is not None:
                        ticker_events.append({
                            'ticker': ticker,
                            'date': candidate['date'],
                            'ohlcv': ohlcv,
                            'stats': stats,
                        })

            except Exception as e:
                print(f"Error collecting data for {ticker}: {e}")
                continue

        _update_job(job_id, 'running', 40, f'Collected {len(ticker_events)} samples')

        # Stage 2: Labeling
        _update_job(job_id, 'running', 45, 'Labeling squeeze events')

        labeled_df = labeling.create_labeled_dataset(ticker_events)

        if labeled_df.empty:
            raise ValueError("No labeled data generated")

        positive_count = labeled_df['label'].sum()
        negative_count = (labeled_df['label'] == 0).sum()

        _update_job(
            job_id,
            'running',
            60,
            f'Labeled {len(labeled_df)} samples ({positive_count} squeezes, {negative_count} non-squeezes)'
        )

        # Stage 3: Training
        _update_job(job_id, 'running', 65, 'Training XGBoost model')

        # Prepare features
        exclude_cols = ['ticker', 'date', 'label']
        feature_cols = [col for col in labeled_df.columns if col not in exclude_cols]

        X = labeled_df[feature_cols].values
        y = labeled_df['label'].values

        # Time-series split
        from sklearn.model_selection import TimeSeriesSplit
        tscv = TimeSeriesSplit(n_splits=3)

        best_model = None
        best_auc = 0
        all_metrics = []

        for fold, (train_idx, val_idx) in enumerate(tscv.split(X)):
            _update_job(
                job_id,
                'running',
                65 + int(20 * (fold / 3)),
                f'Training fold {fold + 1}/3'
            )

            X_train, X_val = X[train_idx], X[val_idx]
            y_train, y_val = y[train_idx], y[val_idx]

            model = XGBClassifier(
                n_estimators=100,
                max_depth=5,
                learning_rate=0.1,
                subsample=0.8,
                colsample_bytree=0.8,
                random_state=42,
                eval_metric='logloss',
                use_label_encoder=False
            )

            model.fit(X_train, y_train)

            y_pred_proba = model.predict_proba(X_val)[:, 1]
            auc = roc_auc_score(y_val, y_pred_proba)

            all_metrics.append({
                'fold': fold + 1,
                'auc': float(auc),
                'train_samples': len(X_train),
                'val_samples': len(X_val)
            })

            if auc > best_auc:
                best_auc = auc
                best_model = model

        # Stage 4: Save Model
        _update_job(job_id, 'running', 90, 'Saving model')

        model_path = settings.model_path.parent / f"{model_name}.pkl"
        model_path.parent.mkdir(parents=True, exist_ok=True)

        # Feature importance
        importance_df = pd.DataFrame({
            'feature': feature_cols,
            'importance': best_model.feature_importances_
        }).sort_values('importance', ascending=False)

        model_data = {
            'model': best_model,
            'feature_names': feature_cols,
            'trained_date': datetime.now().isoformat(),
            'auc': float(best_auc),
            'reference_tickers': reference_tickers,
            'target_ticker': target_ticker,
            'metrics': all_metrics,
            'feature_importance': importance_df.to_dict(orient='records'),
            'training_samples': len(labeled_df),
            'positive_samples': int(positive_count),
            'negative_samples': int(negative_count),
        }

        joblib.dump(model_data, model_path)

        # Complete
        _update_job(
            job_id,
            'completed',
            100,
            'Training completed successfully',
            metrics={
                'auc': float(best_auc),
                'samples': len(labeled_df),
                'positive_rate': float(positive_count / len(labeled_df)),
                'model_path': str(model_path),
                'model_name': model_name,
                'cv_metrics': all_metrics,
                'top_features': importance_df.head(10).to_dict(orient='records')
            }
        )

    except Exception as e:
        _update_job(
            job_id,
            'failed',
            0,
            f'Training failed: {str(e)}',
            error=str(e)
        )


def _update_job(job_id: str, status: str, progress: int, stage: str, metrics: Dict = None, error: str = None):
    """Update job status"""
    if job_id in _training_jobs:
        _training_jobs[job_id].update({
            'status': status,
            'progress': progress,
            'stage': stage,
            'updated_at': datetime.now().isoformat()
        })

        if metrics:
            _training_jobs[job_id]['metrics'] = metrics

        if error:
            _training_jobs[job_id]['error'] = error


def get_training_progress(job_id: str) -> Optional[Dict]:
    """Get current progress for a job"""
    return _training_jobs.get(job_id)


async def list_models() -> List[Dict]:
    """List all available models"""
    models_dir = settings.model_path.parent

    if not models_dir.exists():
        return []

    models = []

    for model_file in models_dir.glob("*.pkl"):
        try:
            model_data = joblib.load(model_file)

            if isinstance(model_data, dict):
                models.append({
                    'name': model_file.stem,
                    'path': str(model_file),
                    'trained_date': model_data.get('trained_date'),
                    'auc': model_data.get('auc'),
                    'samples': model_data.get('training_samples'),
                    'is_active': model_file.name == settings.model_path.name
                })
        except Exception as e:
            print(f"Error loading model {model_file}: {e}")
            continue

    return models


async def activate_model(model_name: str):
    """Switch to a different model"""
    model_path = settings.model_path.parent / f"{model_name}.pkl"

    if not model_path.exists():
        raise ValueError(f"Model not found: {model_name}")

    # Update active model path
    settings.model_path = model_path

    # Reload model in scoring service
    scoring.reload_model()


async def get_model_info(model_name: str) -> Optional[Dict]:
    """Get detailed info about a model"""
    model_path = settings.model_path.parent / f"{model_name}.pkl"

    if not model_path.exists():
        return None

    try:
        model_data = joblib.load(model_path)

        if isinstance(model_data, dict):
            return {
                'name': model_name,
                'trained_date': model_data.get('trained_date'),
                'auc': model_data.get('auc'),
                'metrics': model_data.get('metrics', {}),
                'feature_importance': model_data.get('feature_importance', []),
                'reference_tickers': model_data.get('reference_tickers', []),
                'training_samples': model_data.get('training_samples'),
                'positive_samples': model_data.get('positive_samples'),
                'negative_samples': model_data.get('negative_samples'),
            }
    except Exception as e:
        print(f"Error loading model info: {e}")
        return None
