# Short Squeeze Radar

ML-powered short squeeze prediction and ranking dashboard.

![Educational Use Only](https://img.shields.io/badge/Educational-Use%20Only-yellow)
![Python](https://img.shields.io/badge/Python-3.11+-blue)
![Next.js](https://img.shields.io/badge/Next.js-14+-black)

## Overview

Short Squeeze Radar is a complete intelligence dashboard that predicts short squeeze probability for stocks using machine learning. The system analyzes price action, volume, short interest, and technical indicators to generate squeeze scores.

**Educational purposes only. Not financial advice.**

### Features

**Core Functionality:**
- Real-time squeeze probability scoring
- Interactive dashboard with sortable rankings
- Detailed ticker analysis with historical data
- Free-tier API usage only (yfinance)
- SQLite-based result persistence
- Docker deployment ready

**Interactive Training:**
- Train custom models on specific squeeze events
- Real-time training progress with Server-Sent Events
- Model versioning and management
- Compare multiple trained models
- Activate/switch between different models

**Advanced Forecasting:**
- Monte Carlo simulation for probability curves
- Confidence intervals (10th-90th percentile)
- Risk factor identification
- Interactive Chart.js visualizations
- Multi-day forecast (3-14 days ahead)

## Architecture

### Backend (FastAPI)
- Data fetching from yfinance
- Feature engineering (20+ indicators)
- XGBoost/LightGBM ML scoring
- RESTful JSON API
- SQLite storage

### Frontend (Next.js)
- **Scan Tab**: Interactive squeeze ranking table with sortable columns
- **Train Tab**: Interactive model training with progress tracking
- **Forecast Tab**: Monte Carlo forecasting with confidence intervals
- Detailed ticker modal with OHLCV data
- Preset watchlists for quick scanning
- Model management interface
- Dark mode support
- Real-time updates via Server-Sent Events

### ML Pipeline
- Automated historical data labeling
- Time-series cross-validation (prevents data leakage)
- Feature importance analysis
- Model versioning and persistence
- Background training jobs
- Real-time progress tracking

## Quick Start

### Local Development

#### 1. Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment file
cp ../.env.example .env

# Run backend
uvicorn app.main:app --reload --port 8000
```

Backend will be available at http://localhost:8000

API docs at http://localhost:8000/docs

#### 2. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Copy environment file
cp ../.env.example .env.local

# Run frontend
npm run dev
```

Frontend will be available at http://localhost:3000

### Docker Deployment

```bash
# Build and run both services
docker-compose up --build

# Run in background
docker-compose up -d

# Stop services
docker-compose down
```

## ML Model Training

### 1. Prepare Historical Ticker Data

Create a CSV file with tickers that experienced squeezes:

```csv
ticker
GME
AMC
SPCE
CLOV
```

Save as `backend/data/tickers.csv`

### 2. Run Training Pipeline

```bash
cd backend

# Collect and label data, then train model
python -m app.models.train_model --mode both --ticker-file data/tickers.csv

# Or run separately:
# Data collection only
python -m app.models.train_model --mode collect --ticker-file data/tickers.csv

# Training only
python -m app.models.train_model --mode train --data-file data/labeled_features.csv
```

The trained model will be saved to `backend/app/models/squeeze_xgb.pkl`

### 3. Custom Training Parameters

```bash
python -m app.models.train_model \
  --mode both \
  --ticker-file my_tickers.csv \
  --start-date 2020-01-01 \
  --end-date 2023-12-31
```

## API Endpoints

### GET /health
Health check endpoint

**Response:**
```json
{
  "status": "healthy",
  "service": "short-squeeze-radar",
  "timestamp": "2024-01-15T10:30:00"
}
```

### GET /squeeze/scan
Scan multiple tickers for squeeze probability

**Parameters:**
- `tickers` (string): Comma-separated ticker symbols

**Example:**
```bash
curl "http://localhost:8000/squeeze/scan?tickers=GME,AMC,TSLA"
```

**Response:**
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
Get detailed analysis for a single ticker

**Example:**
```bash
curl "http://localhost:8000/squeeze/ticker/GME"
```

**Response:**
```json
{
  "ticker": "GME",
  "price": 25.50,
  "squeeze_score": 87.3,
  "stats": {
    "short_percent_float": 21.5,
    "days_to_cover": 3.2,
    "float_millions": 76.5,
    "shares_short": 16450000
  },
  "features": { ... },
  "ohlcv": [ ... ]
}
```

## Project Structure

```
squeeze_radar/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app
│   │   ├── config.py            # Settings
│   │   ├── routes/              # API endpoints
│   │   ├── services/            # Business logic
│   │   │   ├── data_fetch.py    # yfinance wrapper
│   │   │   ├── features.py      # Feature engineering
│   │   │   ├── scoring.py       # ML model scoring
│   │   │   ├── labeling.py      # Training data labeling
│   │   │   └── storage.py       # SQLite operations
│   │   └── models/
│   │       ├── train_model.py   # Training pipeline
│   │       └── squeeze_xgb.pkl  # Trained model
│   ├── data/                    # SQLite DB and datasets
│   └── requirements.txt
│
├── frontend/
│   ├── app/                     # Next.js pages
│   ├── components/              # React components
│   │   ├── SqueezeTable.tsx
│   │   ├── TickerDetail.tsx
│   │   └── Filters.tsx
│   ├── lib/                     # API client
│   └── package.json
│
├── docker/
│   ├── backend.Dockerfile
│   └── frontend.Dockerfile
│
├── docker-compose.yml
├── .env.example
├── CLAUDE.md
└── README.md
```

## Features Explained

The ML model uses 20+ features across several categories:

### Price Features
- 1d/5d/10d returns
- Volatility (20-day)
- Distance from SMA20/SMA50
- Price position in 20-day range

### Volume Features
- Volume ratio (5-day/20-day)
- Volume trend

### Short Squeeze Indicators
- Short interest % of float
- Days to cover
- Float size

### Technical Indicators
- RSI (14-day)
- ATR (14-day)
- ATR as % of price

## Configuration

Edit `.env` file:

```bash
# Optional API keys (yfinance works without them)
ALPHA_VANTAGE_API_KEY=your_key_here
FMP_API_KEY=your_key_here

# Data fetching
YF_MAX_WORKERS=4              # Concurrent workers
RATE_LIMIT_DELAY=0.2          # Delay between requests (seconds)

# Model training
SQUEEZE_THRESHOLD=0.5         # 50% price increase = squeeze
SQUEEZE_WINDOW_DAYS=5         # Look 5 days forward

# Frontend
NEXT_PUBLIC_BACKEND_URL=http://localhost:8000
```

## Development

### Backend Code Quality

```bash
cd backend

# Format code
black .

# Lint
ruff check . --fix

# Run tests
pytest
```

### Frontend Development

```bash
cd frontend

# Type checking
npm run build

# Linting
npm run lint
```

## Troubleshooting

### Backend won't start
- Ensure Python 3.11+ is installed
- Activate virtual environment
- Install all requirements: `pip install -r requirements.txt`

### Frontend can't connect to backend
- Check `NEXT_PUBLIC_BACKEND_URL` in `.env.local`
- Ensure backend is running on port 8000
- Check CORS settings in `backend/app/config.py`

### Model returns low scores for everything
- The model needs to be trained first
- Run the training pipeline with historical squeeze data
- Until trained, the system uses a heuristic fallback

### Rate limit errors from yfinance
- Increase `RATE_LIMIT_DELAY` in `.env`
- Reduce `YF_MAX_WORKERS`
- Scan fewer tickers at once

## Educational Disclaimers

- This tool is for educational and research purposes only
- Not financial advice
- Short squeezes are highly unpredictable
- Past performance does not indicate future results
- Always do your own research
- Never invest more than you can afford to lose

## Data Sources

- **yfinance**: Primary data source (free, no API key)
- **AlphaVantage**: Optional fallback (requires free API key)

All data fetching respects rate limits and uses free-tier APIs only.

## License

MIT License - Educational use only

## Credits

Refactored and expanded from [SqueezePredictor](https://github.com/RyanElliott10/SqueezePredictor)

## Contributing

This is an educational project. Contributions welcome:
- Feature improvements
- Bug fixes
- Documentation enhancements
- Additional data sources
- Model improvements

Please ensure all contributions maintain the educational focus and free-tier API usage.
