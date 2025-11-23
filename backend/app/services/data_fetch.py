"""Data fetching layer using yfinance with AlphaVantage fallback"""
import asyncio
from typing import Optional, Dict
import pandas as pd
import yfinance as yf
from datetime import datetime, timedelta

from app.config import settings


async def get_daily_ohlcv_yf(ticker: str, period: str = "3mo") -> Optional[pd.DataFrame]:
    """
    Fetch daily OHLCV data from yfinance

    Args:
        ticker: Stock ticker symbol
        period: Data period (default: 3mo for 3 months)

    Returns:
        DataFrame with columns: date, open, high, low, close, volume
        None if fetch fails
    """

    def _fetch():
        try:
            stock = yf.Ticker(ticker)
            df = stock.history(period=period)

            if df.empty:
                return None

            # Normalize column names
            df.columns = [col.lower() for col in df.columns]
            df.index.name = 'date'
            df = df.reset_index()

            # Keep only OHLCV columns
            required_cols = ['date', 'open', 'high', 'low', 'close', 'volume']
            df = df[[col for col in required_cols if col in df.columns]]

            return df

        except Exception as e:
            print(f"Error fetching OHLCV for {ticker}: {e}")
            return None

    # Run in thread pool to avoid blocking
    loop = asyncio.get_event_loop()
    result = await loop.run_in_executor(None, _fetch)

    # Add rate limiting delay
    await asyncio.sleep(settings.rate_limit_delay)

    return result


async def get_intraday_ohlcv_yf(ticker: str, interval: str = "5m") -> Optional[pd.DataFrame]:
    """
    Fetch intraday OHLCV data from yfinance

    Args:
        ticker: Stock ticker symbol
        interval: Data interval (1m, 2m, 5m, 15m, 30m, 60m, 90m, 1h)

    Returns:
        DataFrame with intraday data or None
    """

    def _fetch():
        try:
            stock = yf.Ticker(ticker)
            # Get last 5 days of intraday data
            df = stock.history(period="5d", interval=interval)

            if df.empty:
                return None

            df.columns = [col.lower() for col in df.columns]
            df.index.name = 'datetime'
            df = df.reset_index()

            return df

        except Exception as e:
            print(f"Error fetching intraday data for {ticker}: {e}")
            return None

    loop = asyncio.get_event_loop()
    result = await loop.run_in_executor(None, _fetch)

    await asyncio.sleep(settings.rate_limit_delay)

    return result


async def get_stats_yf(ticker: str) -> Optional[Dict]:
    """
    Fetch fundamental statistics from yfinance

    Args:
        ticker: Stock ticker symbol

    Returns:
        Dictionary with keys:
            - float_shares: Float shares
            - shares_short: Shares short
            - short_percent_float: Short % of float
            - shares_outstanding: Total shares outstanding
            - days_to_cover: Days to cover ratio
            - avg_volume_10d: 10-day average volume
    """

    def _fetch():
        try:
            stock = yf.Ticker(ticker)
            info = stock.info

            # Extract relevant metrics
            float_shares = info.get('floatShares', 0)
            shares_short = info.get('sharesShort', 0)
            shares_outstanding = info.get('sharesOutstanding', 0)
            avg_volume_10d = info.get('averageDailyVolume10Day', 0)

            # Calculate derived metrics
            short_percent_float = 0
            if float_shares > 0:
                short_percent_float = (shares_short / float_shares) * 100

            days_to_cover = 0
            if avg_volume_10d > 0:
                days_to_cover = shares_short / avg_volume_10d

            return {
                'float_shares': float_shares or 0,
                'shares_short': shares_short or 0,
                'short_percent_float': short_percent_float,
                'shares_outstanding': shares_outstanding or 0,
                'days_to_cover': days_to_cover,
                'avg_volume_10d': avg_volume_10d or 0,
            }

        except Exception as e:
            print(f"Error fetching stats for {ticker}: {e}")
            return None

    loop = asyncio.get_event_loop()
    result = await loop.run_in_executor(None, _fetch)

    await asyncio.sleep(settings.rate_limit_delay)

    return result


async def get_batch_data(tickers: list[str]) -> Dict[str, Dict]:
    """
    Fetch data for multiple tickers concurrently

    Args:
        tickers: List of ticker symbols

    Returns:
        Dictionary mapping ticker to {ohlcv: DataFrame, stats: Dict}
    """
    tasks = []
    for ticker in tickers:
        tasks.append(get_daily_ohlcv_yf(ticker))
        tasks.append(get_stats_yf(ticker))

    results = await asyncio.gather(*tasks, return_exceptions=True)

    # Organize results
    data = {}
    for i, ticker in enumerate(tickers):
        ohlcv_idx = i * 2
        stats_idx = i * 2 + 1

        ohlcv = results[ohlcv_idx] if not isinstance(results[ohlcv_idx], Exception) else None
        stats = results[stats_idx] if not isinstance(results[stats_idx], Exception) else None

        data[ticker] = {
            'ohlcv': ohlcv,
            'stats': stats,
        }

    return data
