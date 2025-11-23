"""Feature engineering for squeeze prediction"""
from typing import Dict
import pandas as pd
import numpy as np


def compute_features(ohlcv: pd.DataFrame, stats: Dict) -> Dict[str, float]:
    """
    Compute all features for squeeze prediction

    Args:
        ohlcv: DataFrame with OHLCV data
        stats: Dictionary with fundamental stats from data_fetch

    Returns:
        Dictionary of numeric features
    """
    if ohlcv is None or ohlcv.empty:
        return {}

    features = {}

    # Price and volume features
    features.update(_compute_price_features(ohlcv))
    features.update(_compute_volume_features(ohlcv))

    # Short squeeze indicators from stats
    features.update(_compute_short_features(stats))

    # Technical indicators
    features.update(_compute_technical_features(ohlcv))

    # Handle any NaN values
    features = {k: float(v) if not pd.isna(v) else 0.0 for k, v in features.items()}

    return features


def _compute_price_features(df: pd.DataFrame) -> Dict[str, float]:
    """Compute price-based features"""
    features = {}

    if 'close' not in df.columns or len(df) < 2:
        return features

    close = df['close'].values

    # Returns over different periods
    if len(close) >= 2:
        features['return_1d'] = (close[-1] / close[-2] - 1) * 100

    if len(close) >= 6:
        features['return_5d'] = (close[-1] / close[-6] - 1) * 100

    if len(close) >= 11:
        features['return_10d'] = (close[-1] / close[-11] - 1) * 100

    # Volatility (20-day std of returns)
    if len(close) >= 21:
        returns = pd.Series(close).pct_change().dropna()
        features['volatility_20d'] = returns.tail(20).std() * 100

    # Distance from moving averages
    if len(close) >= 20:
        sma_20 = pd.Series(close).rolling(20).mean().iloc[-1]
        features['dist_sma20'] = ((close[-1] / sma_20) - 1) * 100

    if len(close) >= 50:
        sma_50 = pd.Series(close).rolling(50).mean().iloc[-1]
        features['dist_sma50'] = ((close[-1] / sma_50) - 1) * 100

    # Price momentum (current vs 20-day low/high)
    if len(close) >= 20:
        low_20 = min(close[-20:])
        high_20 = max(close[-20:])
        if high_20 > low_20:
            features['price_position_20d'] = ((close[-1] - low_20) / (high_20 - low_20)) * 100

    return features


def _compute_volume_features(df: pd.DataFrame) -> Dict[str, float]:
    """Compute volume-based features"""
    features = {}

    if 'volume' not in df.columns or len(df) < 2:
        return features

    volume = df['volume'].values

    # Volume ratios
    if len(volume) >= 6:
        avg_vol_5 = np.mean(volume[-6:-1])  # Exclude current day
        if avg_vol_5 > 0:
            features['vol_ratio_5d'] = volume[-1] / avg_vol_5

    if len(volume) >= 21:
        avg_vol_20 = np.mean(volume[-21:-1])
        if avg_vol_20 > 0:
            features['vol_ratio_20d'] = volume[-1] / avg_vol_20

    # Volume trend (recent vs older)
    if len(volume) >= 11:
        recent_avg = np.mean(volume[-5:])
        older_avg = np.mean(volume[-11:-6])
        if older_avg > 0:
            features['vol_trend'] = (recent_avg / older_avg - 1) * 100

    return features


def _compute_short_features(stats: Dict) -> Dict[str, float]:
    """Compute short interest features"""
    features = {}

    if not stats:
        return features

    # Direct short metrics
    features['short_percent_float'] = stats.get('short_percent_float', 0)
    features['days_to_cover'] = stats.get('days_to_cover', 0)

    # Float size (in millions)
    float_shares = stats.get('float_shares', 0)
    features['float_millions'] = float_shares / 1_000_000 if float_shares > 0 else 0

    # Shares short (in millions)
    shares_short = stats.get('shares_short', 0)
    features['shares_short_millions'] = shares_short / 1_000_000 if shares_short > 0 else 0

    return features


def _compute_technical_features(df: pd.DataFrame) -> Dict[str, float]:
    """Compute technical indicator features"""
    features = {}

    if len(df) < 14:
        return features

    # RSI (14-day)
    if 'close' in df.columns and len(df) >= 15:
        close = pd.Series(df['close'].values)
        delta = close.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()

        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        features['rsi_14'] = rsi.iloc[-1] if not pd.isna(rsi.iloc[-1]) else 50

    # ATR (Average True Range) - 14 day
    if all(col in df.columns for col in ['high', 'low', 'close']) and len(df) >= 15:
        high = df['high'].values
        low = df['low'].values
        close = df['close'].values

        tr = np.maximum(
            high[1:] - low[1:],
            np.maximum(
                abs(high[1:] - close[:-1]),
                abs(low[1:] - close[:-1])
            )
        )

        if len(tr) >= 14:
            atr = pd.Series(tr).rolling(14).mean().iloc[-1]
            features['atr_14'] = atr if not pd.isna(atr) else 0

            # ATR as % of price
            if close[-1] > 0:
                features['atr_pct'] = (atr / close[-1]) * 100

    return features


def compute_intraday_features(intraday_df: pd.DataFrame) -> Dict[str, float]:
    """
    Compute intraday-specific features (optional)

    Args:
        intraday_df: DataFrame with intraday OHLCV data

    Returns:
        Dictionary of intraday features
    """
    features = {}

    if intraday_df is None or intraday_df.empty:
        return features

    if 'close' not in intraday_df.columns:
        return features

    # VWAP distance (today only)
    today_data = intraday_df[intraday_df['datetime'].dt.date == intraday_df['datetime'].iloc[-1].date()]

    if len(today_data) > 0 and all(col in today_data.columns for col in ['close', 'volume', 'high', 'low']):
        typical_price = (today_data['high'] + today_data['low'] + today_data['close']) / 3
        vwap = (typical_price * today_data['volume']).sum() / today_data['volume'].sum()

        current_price = today_data['close'].iloc[-1]
        features['vwap_distance'] = ((current_price / vwap) - 1) * 100 if vwap > 0 else 0

    # Intraday spike factor (max price move in a 5-min period)
    if len(intraday_df) >= 2:
        returns = intraday_df['close'].pct_change().abs()
        features['intraday_max_spike'] = returns.max() * 100 if not returns.empty else 0

    return features
