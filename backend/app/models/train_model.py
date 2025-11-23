"""ML model training pipeline for short squeeze prediction"""
import asyncio
import argparse
from pathlib import Path
from datetime import datetime, timedelta
import pandas as pd
import numpy as np
import joblib

from xgboost import XGBClassifier
from sklearn.metrics import classification_report, roc_auc_score, precision_recall_curve
from sklearn.model_selection import TimeSeriesSplit

import sys
sys.path.append(str(Path(__file__).parent.parent.parent))

from app.config import settings
from app.services import data_fetch, labeling


async def collect_training_data(
    ticker_file: str,
    start_date: datetime,
    end_date: datetime,
    output_file: str = None
):
    """
    Collect and label training data from historical tickers

    Args:
        ticker_file: Path to CSV with tickers (one per line or 'ticker' column)
        start_date: Start date for sampling
        end_date: End date for sampling
        output_file: Path to save labeled dataset CSV
    """
    print(f"=== Collecting Training Data ===")
    print(f"Period: {start_date.date()} to {end_date.date()}")

    # Load tickers
    if Path(ticker_file).exists():
        df = pd.read_csv(ticker_file)
        if 'ticker' in df.columns:
            tickers = df['ticker'].unique().tolist()
        else:
            tickers = df.iloc[:, 0].unique().tolist()
    else:
        raise FileNotFoundError(f"Ticker file not found: {ticker_file}")

    tickers = [t.strip().upper() for t in tickers if t]
    print(f"Loaded {len(tickers)} tickers")

    # Generate sampling dates
    candidates = labeling.generate_training_candidates(
        tickers=tickers,
        start_date=start_date,
        end_date=end_date,
        sample_frequency='W'  # Weekly sampling
    )

    print(f"Generated {len(candidates)} candidate samples")

    # Fetch data for each candidate
    ticker_events = []

    for i, candidate in enumerate(candidates):
        ticker = candidate['ticker']
        date = candidate['date']

        if (i + 1) % 50 == 0:
            print(f"Processed {i + 1}/{len(candidates)} candidates...")

        try:
            # Fetch extended data (need future data for labeling)
            extended_end = date + timedelta(days=90)
            ohlcv = await data_fetch.get_daily_ohlcv_yf(ticker)
            stats = await data_fetch.get_stats_yf(ticker)

            if ohlcv is None or stats is None:
                continue

            # Ensure we have enough history
            ohlcv['date'] = pd.to_datetime(ohlcv['date'])
            if len(ohlcv[ohlcv['date'] <= date]) < 20:
                continue

            ticker_events.append({
                'ticker': ticker,
                'date': date,
                'ohlcv': ohlcv,
                'stats': stats,
            })

        except Exception as e:
            print(f"Error fetching {ticker} on {date}: {e}")
            continue

    print(f"Successfully fetched data for {len(ticker_events)} samples")

    # Create labeled dataset
    print("Labeling dataset...")
    labeled_df = labeling.create_labeled_dataset(ticker_events)

    if labeled_df.empty:
        print("No labeled data generated!")
        return None

    print(f"Created dataset with {len(labeled_df)} samples")
    print(f"Positive labels (squeeze): {labeled_df['label'].sum()}")
    print(f"Negative labels (no squeeze): {(labeled_df['label'] == 0).sum()}")

    # Save to CSV
    if output_file is None:
        output_file = settings.db_path.parent / "labeled_features.csv"

    labeled_df.to_csv(output_file, index=False)
    print(f"✓ Saved labeled dataset to {output_file}")

    return labeled_df


def train_model(data_file: str, output_model_path: str = None):
    """
    Train XGBoost model on labeled dataset

    Args:
        data_file: Path to labeled CSV
        output_model_path: Path to save trained model
    """
    print(f"\n=== Training Model ===")

    # Load data
    df = pd.read_csv(data_file)
    print(f"Loaded {len(df)} samples from {data_file}")

    if 'label' not in df.columns:
        raise ValueError("Dataset must have 'label' column")

    # Prepare features and labels
    exclude_cols = ['ticker', 'date', 'label']
    feature_cols = [col for col in df.columns if col not in exclude_cols]

    X = df[feature_cols].values
    y = df['label'].values

    print(f"Features: {len(feature_cols)}")
    print(f"Samples: {len(X)}")
    print(f"Positive rate: {y.mean():.2%}")

    # Time-series split for validation
    tscv = TimeSeriesSplit(n_splits=3)

    best_model = None
    best_auc = 0

    for fold, (train_idx, val_idx) in enumerate(tscv.split(X)):
        print(f"\n--- Fold {fold + 1} ---")

        X_train, X_val = X[train_idx], X[val_idx]
        y_train, y_val = y[train_idx], y[val_idx]

        # Train XGBoost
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

        # Evaluate
        y_pred_proba = model.predict_proba(X_val)[:, 1]
        y_pred = (y_pred_proba > 0.5).astype(int)

        auc = roc_auc_score(y_val, y_pred_proba)
        print(f"Validation AUC: {auc:.4f}")

        print("\nClassification Report:")
        print(classification_report(y_val, y_pred, zero_division=0))

        if auc > best_auc:
            best_auc = auc
            best_model = model

    print(f"\n✓ Best Model AUC: {best_auc:.4f}")

    # Save model
    if output_model_path is None:
        output_model_path = settings.model_path

    output_model_path.parent.mkdir(parents=True, exist_ok=True)

    model_data = {
        'model': best_model,
        'feature_names': feature_cols,
        'trained_date': datetime.now().isoformat(),
        'auc': best_auc,
    }

    joblib.dump(model_data, output_model_path)
    print(f"✓ Saved model to {output_model_path}")

    # Feature importance
    if hasattr(best_model, 'feature_importances_'):
        importance_df = pd.DataFrame({
            'feature': feature_cols,
            'importance': best_model.feature_importances_
        }).sort_values('importance', ascending=False)

        print("\nTop 10 Features:")
        print(importance_df.head(10).to_string(index=False))

    return best_model


async def main():
    """Main training pipeline"""
    parser = argparse.ArgumentParser(description="Train short squeeze prediction model")
    parser.add_argument('--mode', choices=['collect', 'train', 'both'], default='both',
                        help='Run data collection, training, or both')
    parser.add_argument('--ticker-file', type=str, default='tickers.csv',
                        help='Path to ticker CSV file')
    parser.add_argument('--start-date', type=str, default='2020-01-01',
                        help='Start date for data collection (YYYY-MM-DD)')
    parser.add_argument('--end-date', type=str, default='2023-12-31',
                        help='End date for data collection (YYYY-MM-DD)')
    parser.add_argument('--data-file', type=str,
                        default=str(settings.db_path.parent / "labeled_features.csv"),
                        help='Path to labeled dataset CSV')

    args = parser.parse_args()

    start_date = datetime.strptime(args.start_date, '%Y-%m-%d')
    end_date = datetime.strptime(args.end_date, '%Y-%m-%d')

    if args.mode in ['collect', 'both']:
        df = await collect_training_data(
            ticker_file=args.ticker_file,
            start_date=start_date,
            end_date=end_date,
            output_file=args.data_file
        )

        if df is None or df.empty:
            print("Data collection failed!")
            return

    if args.mode in ['train', 'both']:
        if not Path(args.data_file).exists():
            print(f"Data file not found: {args.data_file}")
            print("Run with --mode collect first")
            return

        train_model(args.data_file)

    print("\n✓ Training pipeline complete!")


if __name__ == "__main__":
    asyncio.run(main())
