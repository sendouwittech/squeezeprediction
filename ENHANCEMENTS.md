# Interactive Training & Forecasting Features

## Interactive Model Training

The dashboard now includes an interactive training interface accessible via the "Train Model" tab.

### How to Train a Custom Model:

1. **Navigate to the Train Tab** in the dashboard
2. **Select Reference Tickers**: Add historical squeeze stocks (GME, AMC, etc.)
   - Pre-populated with known squeeze events
   - Add custom tickers by typing and pressing Enter
3. **Optional Target Ticker**: Specify a specific ticker to optimize for
4. **Set Date Range**: Choose the historical period (default: 2020-2023)
5. **Click "Start Training"**

### Training Process:

The system will:
1. Fetch historical OHLCV data for all reference tickers
2. Label squeeze events (50%+ price increase within 5 days)
3. Extract 20+ features for each data point
4. Train XGBoost model with time-series validation
5. Save model with metrics and feature importance

### Real-Time Progress Tracking:

- Live progress bar (0-100%)
- Stage updates ("Collecting data", "Training fold 2/3", etc.)
- Final metrics display (AUC score, sample counts)
- Top feature importance rankings
- Automatic model activation upon completion

### Model Management:

- View all trained models
- Compare AUC scores and training samples
- Switch between models (activate different versions)
- See which model is currently active

### API Endpoints:

**POST /training/train**
Start a new training job

```bash
curl -X POST http://localhost:8000/training/train \
  -H "Content-Type: application/json" \
  -d '{
    "reference_tickers": ["GME", "AMC", "SPCE"],
    "target_ticker": "TSLA",
    "start_date": "2020-01-01",
    "end_date": "2023-12-31",
    "model_name": "custom_model_v1"
  }'
```

**GET /training/train/stream/{job_id}**
Real-time training progress via Server-Sent Events

**GET /training/models**
List all available models

**POST /training/models/{model_name}/activate**
Activate a specific model

---

## Advanced Forecasting

The "Forecast" tab provides Monte Carlo simulation-based probability forecasting.

### How to Generate a Forecast:

1. **Navigate to the Forecast Tab**
2. **Enter Ticker Symbol** (e.g., GME)
3. **Select Forecast Horizon**: 3, 5, 7, or 14 days ahead
4. **Click "Generate Forecast"**

### Forecast Output:

The system generates:

1. **Probability Curve Chart**:
   - Main prediction line (mean probability)
   - Upper bound (90th percentile)
   - Lower bound (10th percentile)
   - Interactive Chart.js visualization

2. **Current Squeeze Probability**:
   - Immediate squeeze risk level
   - Color-coded recommendation (red/yellow/green)

3. **Risk Factors**:
   - High short interest
   - Days to cover
   - Volume surges
   - Price volatility
   - Recent momentum
   - Each with severity rating

4. **Recommendation**:
   - Action: "High/Moderate/Low Squeeze Risk"
   - Trend: "increasing" or "decreasing"
   - Confidence level based on number of risk factors

### Monte Carlo Simulation:

The forecasting engine runs 100 scenarios for each day:
- Simulates volume changes (log-normal distribution)
- Models price movement (normal distribution)
- Accounts for volatility variations
- Considers short interest dynamics
- Computes probability distribution

### API Endpoint:

**POST /training/predict/forecast**

```bash
curl "http://localhost:8000/training/predict/forecast?ticker=GME&days_ahead=5"
```

**Response:**
```json
{
  "ticker": "GME",
  "current_probability": 73.5,
  "forecast": [
    {
      "day": 0,
      "date": "2024-01-15",
      "probability": 73.5,
      "lower_bound": 65.2,
      "upper_bound": 82.1,
      "std_dev": 5.3
    },
    ...
  ],
  "risk_factors": [
    {
      "factor": "High Short Interest",
      "severity": "high",
      "value": "21.5%",
      "description": "Significant short interest increases squeeze potential"
    }
  ],
  "recommendation": {
    "action": "High Squeeze Risk",
    "color": "red",
    "description": "Very high squeeze probability...",
    "trend": "increasing",
    "confidence": "high"
  }
}
```

---

## Technical Implementation

### Backend Architecture:

**Training Manager** (`training_manager.py`):
- Background job execution with `asyncio.create_task`
- Global job tracking dictionary
- Progress updates via state mutation
- Model persistence with joblib

**Forecasting Service** (`forecasting.py`):
- Monte Carlo scenario generation
- Statistical aggregation (mean, percentiles)
- Risk factor identification logic
- Recommendation engine

**SSE Streaming**:
```python
@router.get("/train/stream/{job_id}")
async def stream_training_progress(job_id: str):
    async def event_stream():
        while True:
            progress = training_manager.get_training_progress(job_id)
            yield f"data: {json.dumps(progress)}\n\n"
            if progress.get('status') in ['completed', 'failed']:
                break
            await asyncio.sleep(1)
    return StreamingResponse(event_stream(), media_type="text/event-stream")
```

### Frontend Architecture:

**TrainingPanel.tsx**:
- Form for ticker/date selection
- Real-time progress via EventSource API
- Fallback to polling if SSE fails
- Model manager integration

**ForecastingPanel.tsx**:
- Chart.js integration for visualizations
- Risk factor display with severity badges
- Confidence interval rendering

**ModelManager.tsx**:
- Model list with AUC scores
- Activate/switch functionality
- Refresh capability

---

## Use Cases

### 1. Custom Ticker Analysis
**Scenario**: You want to predict squeeze probability for a specific stock based on its peers.

**Steps**:
1. Identify similar stocks that squeezed (e.g., small-cap tech)
2. Train Tab → Add reference tickers
3. Set target ticker
4. Train model
5. Forecast Tab → Generate 7-day forecast
6. Review risk factors

### 2. Model Experimentation
**Scenario**: Test different training datasets to optimize predictions.

**Steps**:
1. Train Model A: Recent data (2022-2023)
2. Train Model B: Historical data (2020-2021)
3. Train Model C: Specific sector only
4. Compare AUC scores
5. Activate best performing model

### 3. Daily Monitoring
**Scenario**: Track squeeze risk for a watchlist.

**Steps**:
1. Scan Tab → Enter watchlist
2. Sort by squeeze_score
3. For high-scoring tickers → Forecast Tab
4. Review 5-day probability curve
5. Check risk factors for catalysts

---

## Configuration

### Training Settings (backend/.env):

```bash
# Squeeze labeling threshold (50% = 0.5)
SQUEEZE_THRESHOLD=0.5

# Days to look ahead for squeeze event
SQUEEZE_WINDOW_DAYS=5

# Model storage path
MODEL_PATH=app/models/squeeze_xgb.pkl
```

### Forecasting Settings:

Modify in `forecasting.py`:
- `_generate_scenarios()`: Adjust simulation parameters
- `_identify_risk_factors()`: Customize thresholds
- `_generate_recommendation()`: Change risk levels

---

## Performance Notes

**Training Time**:
- 5 tickers × 10 samples each = ~2 minutes
- 15 tickers × 10 samples each = ~5 minutes
- Network latency from yfinance is the bottleneck

**Forecast Speed**:
- Single ticker, 5 days ahead = ~2-3 seconds
- 100 Monte Carlo scenarios per day
- Feature computation is fast (<100ms)

**Optimization Tips**:
- Use fewer reference tickers for quick experiments
- Cache yfinance data locally (future enhancement)
- Reduce Monte Carlo scenarios for faster forecasts
- Train models during off-hours

---

## Troubleshooting

### Training fails with "No labeled data generated"
- Check reference tickers are valid
- Ensure date range includes trading days
- Verify yfinance can fetch the data
- Some tickers may not have sufficient history

### SSE connection errors
- Frontend will auto-fallback to polling
- Check CORS settings in backend
- Verify backend is running
- Browser may limit concurrent SSE connections

### Model not activating
- Check model file exists in `backend/app/models/`
- Verify filename matches the model name
- Restart backend after manual model file changes
- Check file permissions

### Forecast probabilities seem off
- Model may need retraining on recent data
- Check if active model is appropriate for ticker
- Monte Carlo variance is expected (use confidence intervals)
- Consider training sector-specific models

---

## Future Enhancements

Potential additions:
- [ ] Historical squeeze event database
- [ ] Backtesting framework
- [ ] Sentiment analysis integration
- [ ] Multi-model ensemble predictions
- [ ] Automated retraining scheduler
- [ ] WebSocket for live price updates
- [ ] Export forecasts to CSV
- [ ] Email/Discord alerts
- [ ] Mobile-responsive improvements
