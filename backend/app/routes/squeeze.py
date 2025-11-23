"""Squeeze scanning and ranking endpoints"""
from fastapi import APIRouter, HTTPException, Query
from typing import List

from app.services import data_fetch, features, scoring

router = APIRouter()


@router.get("/scan")
async def scan_tickers(tickers: str = Query(..., description="Comma-separated ticker symbols")):
    """
    Scan multiple tickers and return squeeze probabilities ranked by score

    Args:
        tickers: Comma-separated list of ticker symbols (e.g., "GME,AMC,TSLA")

    Returns:
        List of tickers with squeeze scores, sorted by score descending
    """
    ticker_list = [t.strip().upper() for t in tickers.split(",") if t.strip()]

    if not ticker_list:
        raise HTTPException(status_code=400, detail="No valid tickers provided")

    if len(ticker_list) > 50:
        raise HTTPException(status_code=400, detail="Maximum 50 tickers per scan")

    results = []

    for ticker in ticker_list:
        try:
            # Fetch data
            ohlcv = await data_fetch.get_daily_ohlcv_yf(ticker)
            stats = await data_fetch.get_stats_yf(ticker)

            if ohlcv is None or stats is None:
                continue

            # Compute features
            feature_dict = features.compute_features(ohlcv, stats)

            # Get squeeze score
            score = scoring.predict_squeeze_probability(feature_dict)

            # Build response
            latest_price = ohlcv['close'].iloc[-1] if not ohlcv.empty else 0

            results.append({
                "ticker": ticker,
                "price": round(latest_price, 2),
                "short_int_pct": round(stats.get("short_percent_float", 0), 2),
                "days_to_cover": round(stats.get("days_to_cover", 0), 2),
                "vol_ratio_5": round(feature_dict.get("vol_ratio_5d", 0), 2),
                "squeeze_score": round(score * 100, 2),
            })

        except Exception as e:
            print(f"Error processing {ticker}: {e}")
            continue

    # Sort by squeeze_score descending
    results.sort(key=lambda x: x["squeeze_score"], reverse=True)

    return results


@router.get("/ticker/{symbol}")
async def get_ticker_detail(symbol: str):
    """
    Get detailed squeeze analysis for a single ticker

    Args:
        symbol: Stock ticker symbol

    Returns:
        Detailed metrics including OHLCV data, features, and squeeze score
    """
    symbol = symbol.upper()

    try:
        # Fetch data
        ohlcv = await data_fetch.get_daily_ohlcv_yf(symbol)
        stats = await data_fetch.get_stats_yf(symbol)

        if ohlcv is None or stats is None:
            raise HTTPException(status_code=404, detail=f"Data not found for {symbol}")

        # Compute features
        feature_dict = features.compute_features(ohlcv, stats)

        # Get squeeze score
        score = scoring.predict_squeeze_probability(feature_dict)

        # Build detailed response
        return {
            "ticker": symbol,
            "price": round(ohlcv['close'].iloc[-1], 2),
            "squeeze_score": round(score * 100, 2),
            "stats": {
                "short_percent_float": round(stats.get("short_percent_float", 0), 2),
                "days_to_cover": round(stats.get("days_to_cover", 0), 2),
                "float_millions": round(stats.get("float_shares", 0) / 1_000_000, 2),
                "shares_short": stats.get("shares_short", 0),
            },
            "features": {k: round(v, 4) for k, v in feature_dict.items()},
            "ohlcv": ohlcv.tail(30).to_dict(orient="records"),  # Last 30 days
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing {symbol}: {str(e)}")
