"""Training management endpoints"""
from fastapi import APIRouter, HTTPException, BackgroundTasks
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
import asyncio
import json

from app.services import training_manager

router = APIRouter()


class TrainingRequest(BaseModel):
    """Request to train a new model"""
    reference_tickers: List[str]  # Historical squeeze tickers for training
    target_ticker: Optional[str] = None  # Optional: specific ticker to optimize for
    start_date: str = "2020-01-01"
    end_date: str = "2023-12-31"
    model_name: Optional[str] = None  # Optional: custom model name


class SqueezeEventRequest(BaseModel):
    """Add a historical squeeze event"""
    ticker: str
    event_date: str
    peak_price: float
    start_price: float
    notes: Optional[str] = None


@router.post("/train")
async def start_training(request: TrainingRequest, background_tasks: BackgroundTasks):
    """
    Start training a new model on historical squeeze data

    Returns training job ID for progress tracking
    """
    try:
        job_id = await training_manager.start_training_job(
            reference_tickers=request.reference_tickers,
            target_ticker=request.target_ticker,
            start_date=datetime.strptime(request.start_date, "%Y-%m-%d"),
            end_date=datetime.strptime(request.end_date, "%Y-%m-%d"),
            model_name=request.model_name
        )

        return {
            "job_id": job_id,
            "status": "started",
            "message": f"Training started with {len(request.reference_tickers)} reference tickers"
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start training: {str(e)}")


@router.get("/train/progress/{job_id}")
async def get_training_progress(job_id: str):
    """Get progress for a training job"""
    progress = training_manager.get_training_progress(job_id)

    if progress is None:
        raise HTTPException(status_code=404, detail="Training job not found")

    return progress


@router.get("/train/stream/{job_id}")
async def stream_training_progress(job_id: str):
    """Stream real-time training progress using Server-Sent Events"""

    async def event_stream():
        while True:
            progress = training_manager.get_training_progress(job_id)

            if progress is None:
                yield f"data: {json.dumps({'error': 'Job not found'})}\n\n"
                break

            yield f"data: {json.dumps(progress)}\n\n"

            if progress.get('status') in ['completed', 'failed']:
                break

            await asyncio.sleep(1)

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@router.get("/models")
async def list_models():
    """List all available trained models"""
    models = await training_manager.list_models()
    return models


@router.post("/models/{model_name}/activate")
async def activate_model(model_name: str):
    """Activate a specific model for predictions"""
    try:
        await training_manager.activate_model(model_name)
        return {"status": "success", "active_model": model_name}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/models/{model_name}")
async def get_model_info(model_name: str):
    """Get detailed information about a model"""
    info = await training_manager.get_model_info(model_name)

    if info is None:
        raise HTTPException(status_code=404, detail="Model not found")

    return info


@router.post("/squeeze-events")
async def add_squeeze_event(event: SqueezeEventRequest):
    """Add a historical squeeze event to the database"""
    from app.services import storage

    try:
        await storage.add_squeeze_event(
            ticker=event.ticker,
            event_date=event.event_date,
            peak_price=event.peak_price,
            start_price=event.start_price,
            notes=event.notes
        )

        return {"status": "success", "message": f"Added squeeze event for {event.ticker}"}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/squeeze-events")
async def get_squeeze_events(ticker: Optional[str] = None):
    """Get historical squeeze events"""
    from app.services import storage

    events = await storage.get_squeeze_events(ticker)
    return events


@router.post("/predict/forecast")
async def forecast_squeeze(ticker: str, days_ahead: int = 5):
    """
    Generate a forecast for squeeze probability over next N days

    Returns probability curve with confidence intervals
    """
    from app.services import forecasting

    try:
        forecast = await forecasting.generate_forecast(ticker, days_ahead)
        return forecast

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Forecasting failed: {str(e)}")
