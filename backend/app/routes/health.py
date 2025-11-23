"""Health check endpoint"""
from fastapi import APIRouter
from datetime import datetime

router = APIRouter()


@router.get("/health")
async def health_check():
    """Health check endpoint for monitoring"""
    return {
        "status": "healthy",
        "service": "short-squeeze-radar",
        "timestamp": datetime.utcnow().isoformat(),
    }
