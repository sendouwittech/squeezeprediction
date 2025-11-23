"""FastAPI application entry point"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routes import health, squeeze, ticker, training

app = FastAPI(
    title="Short Squeeze Radar API",
    description="ML-powered short squeeze prediction and ranking system",
    version="1.0.0",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(health.router, tags=["health"])
app.include_router(squeeze.router, prefix="/squeeze", tags=["squeeze"])
app.include_router(ticker.router, prefix="/ticker", tags=["ticker"])
app.include_router(training.router, prefix="/training", tags=["training"])


@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    from app.services import storage

    # Ensure data directory exists
    settings.db_path.parent.mkdir(parents=True, exist_ok=True)

    # Initialize database
    await storage.init_database()

    print(f"✓ Short Squeeze Radar API started")
    print(f"✓ Database: {settings.db_path}")
    print(f"✓ Model path: {settings.model_path}")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    print("✓ Short Squeeze Radar API shutting down")
