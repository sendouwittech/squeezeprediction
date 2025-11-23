"""Configuration management for Short Squeeze Radar backend"""
import os
from pathlib import Path
from typing import Optional

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings"""

    # API Keys (optional)
    alpha_vantage_api_key: Optional[str] = None
    fmp_api_key: Optional[str] = None

    # Data fetching
    yf_max_workers: int = 4
    rate_limit_delay: float = 0.2  # seconds between API calls

    # Model settings
    model_path: Path = Path(__file__).parent / "models" / "squeeze_xgb.pkl"

    # Database
    db_path: Path = Path(__file__).parent.parent / "data" / "squeeze_radar.db"

    # Feature engineering
    lookback_days: int = 30
    squeeze_threshold: float = 0.5  # 50% price increase
    squeeze_window_days: int = 5

    # API settings
    cors_origins: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]

    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "ignore"  # Ignore extra fields like NEXT_PUBLIC_BACKEND_URL
        protected_namespaces = ()  # Allow model_ prefix


settings = Settings()
