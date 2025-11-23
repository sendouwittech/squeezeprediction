# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Short Squeeze Radar is an intelligence dashboard that predicts short squeeze probability for stocks using machine learning. The system consists of three main components:

1. **Python FastAPI Backend** - Data fetching, feature engineering, ML scoring
2. **Next.js Dashboard** - Interactive UI for viewing ranked tickers
3. **ML Training Pipeline** - XGBoost/LightGBM model training on historical squeeze events

**Source Inspiration**: Refactored from https://github.com/RyanElliott10/SqueezePredictor

## Development Commands

### Backend

```bash
# From backend/ directory
pip install -r requirements.txt

# Run development server
uvicorn app.main:app --reload --port 8000

# Train ML model
python -m app.models.train_model

# Format code
ruff check . --fix
black .
```

### Frontend

```bash
# From frontend/ directory
npm install

# Run development server
npm run dev

# Build for production
npm run build
npm start
```

### Docker

```bash
# From root directory
docker-compose up --build

# Backend only
docker-compose up backend

# Frontend only
docker-compose up frontend
```

## Architecture

### Data Flow

```
User Input (tickers)
  → Frontend (Next.js)
  → Backend API (/squeeze/scan)
  → Data Fetch (yfinance)
  → Feature Engineering
  → ML Model Scoring
  → Ranked Results (JSON)
  → Frontend Display
```

### Backend Structure

**Routes** (`backend/app/routes/`):
- `health.py` - Health check endpoint
- `squeeze.py` - Main squeeze scanning and ranking
- `ticker.py` - Individual ticker detail

**Services** (`backend/app/services/`):
- `data_fetch.py` - yfinance wrapper with AlphaVantage fallback
- `features.py` - Feature engineering logic
- `scoring.py` - ML model loading and prediction
- `labeling.py` - Historical squeeze event labeling for training
- `storage.py` - SQLite persistence

**Models** (`backend/app/models/`):
- `train_model.py` - Training pipeline script
- `squeeze_xgb.pkl` - Serialized model file (joblib)

### Frontend Structure

**Components** (`frontend/components/`):
- `SqueezeTable.tsx` - Sortable table with color-coded scores
- `TickerDetail.tsx` - Chart and feature breakdown
- `Filters.tsx` - Ticker input and universe selection

## API Endpoints

### GET /health
Health check for backend service.

### GET /squeeze/scan
Scans multiple tickers and returns squeeze probabilities.

**Query params**: `?tickers=GME,AMC,TSLA`

**Response**:
```json
[
  {
    "ticker": "GME",
    "price": 25.50,
    "short_int_pct": 21.5,
    "days_to_cover": 3.2,
    "vol_ratio_5": 2.8,
    "squeeze_score": 87.3
  }
]
```

### GET /squeeze/ticker/{symbol}
Returns detailed metrics for a single ticker.

**Response**: Full OHLCV data + feature breakdown + squeeze score.

## Feature Engineering

Features are computed in `backend/app/services/features.py`:

**Price/Volume Features**:
- 1d/5d/10d returns
- Volume ratio (current ÷ 20-day avg)
- 20-day volatility
- Distance to SMA20/SMA50

**Short Squeeze Indicators**:
- Short interest % of float
- Days to cover (short interest ÷ avg daily volume)
- Float in millions

**Intraday Features** (optional):
- VWAP distance
- High/low wick ratios
- Intraday spike factor

All features must be numeric and handle missing data gracefully.

## ML Model Training

### Labeling Logic

Historical squeeze events are labeled in `backend/app/services/labeling.py`:

```
If within N days, price reaches ≥ close × (1 + threshold):
  label = 1 (squeeze occurred)
Else:
  label = 0 (no squeeze)
```

### Training Process

1. Load historical squeeze ticker CSV
2. Fetch OHLCV data for each ticker/date
3. Compute features
4. Apply labeling rule
5. Split data with time-series awareness (no future leakage)
6. Train XGBoost classifier
7. Evaluate with time-split validation
8. Save model to `squeeze_xgb.pkl`

**Critical**: Use time-series cross-validation to prevent look-ahead bias.

## Data Sources

**Primary**: yfinance (free, no API key required)
- Daily OHLCV: `get_daily_ohlcv_yf(ticker)`
- Intraday data: `get_intraday_ohlcv_yf(ticker)`
- Stats (float, short interest): `get_stats_yf(ticker)`

**Fallback**: AlphaVantage (optional, requires API key)

All data fetching must respect rate limits and use worker pools (`YF_MAX_WORKERS` in .env).

## Environment Configuration

`.env` file should contain:

```bash
# Optional API keys
ALPHA_VANTAGE_API_KEY=
FMP_API_KEY=

# Backend config
YF_MAX_WORKERS=4

# Frontend config
NEXT_PUBLIC_BACKEND_URL=http://localhost:8000
```

## Key Patterns

### Model Loading
Load the ML model once at startup (lazy loading in `scoring.py`) to avoid repeated disk I/O.

### SQLite Usage
Preserve the original repo's SQLite approach for:
- Watchlist persistence
- Historical scan results
- Caching ticker stats

### Free-Tier Only
The entire system must run on free APIs. Design all data fetching with rate limits and fallbacks in mind.

### Educational Guardrails
- Display educational disclaimers
- Respect API rate limits
- Use time-series validation to prevent data leakage
- No future data in training

## Testing Strategy

### Backend Tests
- Unit tests for feature engineering functions
- Mock yfinance responses
- Validate feature output shapes and types
- Test labeling logic with synthetic data

### Frontend Tests
- Component rendering
- Sort/filter functionality
- API integration tests

## Repository Migration Notes

**From original SqueezePredictor repo, keep**:
- SQLite database pattern
- Watchlist → historical scan concept
- Daily ticker scanning logic

**Replace**:
- Yahoo Finance scraping → yfinance library
- Custom hashtable implementations → pandas DataFrames
- One-off scripts → FastAPI route handlers
- Local file watchlists → SQLite or JSON API

## Future Enhancements

Potential stretch goals (not required for MVP):
- Watchlist persistence across sessions
- Sentiment analysis (Reddit/Twitter)
- Backtesting module with historical performance
- Live WebSocket updates
- Discord/Telegram alert integration
