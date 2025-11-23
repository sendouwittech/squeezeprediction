"""Labeling service for historical squeeze events"""
from typing import List, Dict, Tuple
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

from app.config import settings


def label_squeeze_event(
    ohlcv: pd.DataFrame,
    reference_date: datetime,
    threshold: float = None,
    window_days: int = None
) -> int:
    """
    Label whether a squeeze occurred within the window

    Args:
        ohlcv: DataFrame with OHLCV data
        reference_date: Date to check from
        threshold: Price increase threshold (default from settings)
        window_days: Days forward to check (default from settings)

    Returns:
        1 if squeeze occurred, 0 otherwise
    """
    if threshold is None:
        threshold = settings.squeeze_threshold

    if window_days is None:
        window_days = settings.squeeze_window_days

    if ohlcv.empty or 'date' not in ohlcv.columns or 'close' not in ohlcv.columns:
        return 0

    # Ensure date column is datetime
    ohlcv['date'] = pd.to_datetime(ohlcv['date'])

    # Find reference price
    ref_data = ohlcv[ohlcv['date'] == reference_date]
    if ref_data.empty:
        return 0

    reference_price = ref_data['close'].iloc[0]

    # Look forward window_days
    end_date = reference_date + timedelta(days=window_days)
    future_data = ohlcv[(ohlcv['date'] > reference_date) & (ohlcv['date'] <= end_date)]

    if future_data.empty:
        return 0

    # Check if any close price exceeds threshold
    max_price = future_data['close'].max()
    price_increase = (max_price / reference_price) - 1

    return 1 if price_increase >= threshold else 0


def create_labeled_dataset(
    ticker_events: List[Dict],
    threshold: float = None,
    window_days: int = None
) -> pd.DataFrame:
    """
    Create labeled dataset from historical ticker events

    Args:
        ticker_events: List of dicts with keys: ticker, date, ohlcv, stats
        threshold: Price increase threshold for labeling
        window_days: Days to look forward for squeeze

    Returns:
        DataFrame with features and labels
    """
    from app.services import features as feat_module

    if threshold is None:
        threshold = settings.squeeze_threshold

    if window_days is None:
        window_days = settings.squeeze_window_days

    labeled_data = []

    for event in ticker_events:
        ticker = event.get('ticker')
        date = event.get('date')
        ohlcv = event.get('ohlcv')
        stats = event.get('stats')

        if not all([ticker, date, ohlcv is not None, stats is not None]):
            continue

        try:
            # Compute features as of the reference date
            # Filter ohlcv to only include data up to reference date
            ref_date = pd.to_datetime(date)
            historical_ohlcv = ohlcv[pd.to_datetime(ohlcv['date']) <= ref_date]

            if len(historical_ohlcv) < 20:  # Need minimum history
                continue

            # Compute features
            feature_dict = feat_module.compute_features(historical_ohlcv, stats)

            # Compute label
            label = label_squeeze_event(ohlcv, ref_date, threshold, window_days)

            # Combine into row
            row = {
                'ticker': ticker,
                'date': date,
                'label': label,
                **feature_dict
            }

            labeled_data.append(row)

        except Exception as e:
            print(f"Error labeling {ticker} on {date}: {e}")
            continue

    if not labeled_data:
        return pd.DataFrame()

    df = pd.DataFrame(labeled_data)

    # Fill any remaining NaN values
    numeric_cols = df.select_dtypes(include=[np.number]).columns
    df[numeric_cols] = df[numeric_cols].fillna(0)

    return df


def generate_training_candidates(
    tickers: List[str],
    start_date: datetime,
    end_date: datetime,
    sample_frequency: str = 'W'
) -> List[Dict]:
    """
    Generate candidate dates for training data collection

    This creates a list of ticker-date combinations to fetch and label.
    Use weekly or monthly sampling to avoid overfitting on daily noise.

    Args:
        tickers: List of ticker symbols
        start_date: Start date for sampling
        end_date: End date for sampling
        sample_frequency: Pandas frequency string ('D', 'W', 'M')

    Returns:
        List of dicts with ticker and date
    """
    candidates = []

    date_range = pd.date_range(start=start_date, end=end_date, freq=sample_frequency)

    for ticker in tickers:
        for date in date_range:
            candidates.append({
                'ticker': ticker,
                'date': date,
            })

    return candidates


def split_by_time(
    df: pd.DataFrame,
    date_column: str = 'date',
    train_ratio: float = 0.7,
    val_ratio: float = 0.15
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Split dataset by time to prevent data leakage

    Args:
        df: Input DataFrame
        date_column: Name of date column
        train_ratio: Fraction for training
        val_ratio: Fraction for validation

    Returns:
        (train_df, val_df, test_df)
    """
    if df.empty or date_column not in df.columns:
        return pd.DataFrame(), pd.DataFrame(), pd.DataFrame()

    # Sort by date
    df = df.sort_values(date_column).reset_index(drop=True)

    n = len(df)
    train_end = int(n * train_ratio)
    val_end = int(n * (train_ratio + val_ratio))

    train_df = df.iloc[:train_end]
    val_df = df.iloc[train_end:val_end]
    test_df = df.iloc[val_end:]

    return train_df, val_df, test_df
