"""Application configuration loaded safely from environment variables."""

from __future__ import annotations

import os
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

BASE_DIR = Path(__file__).resolve().parents[1]
DATASETS_DIR = BASE_DIR / "datasets"
RAW_DATA_DIR = DATASETS_DIR / "raw"
PROCESSED_DATA_DIR = DATASETS_DIR / "processed"
MODELS_DIR = BASE_DIR / "models"
LOCAL_STORE_PATH = PROCESSED_DATA_DIR / "campaigns_store.json"

PROCESSED_POSTS_PATH = PROCESSED_DATA_DIR / "posts_clean.csv"
CREATORS_SUMMARY_PATH = PROCESSED_DATA_DIR / "creators_summary.csv"
CATEGORY_TRENDS_PATH = PROCESSED_DATA_DIR / "category_trends.csv"

METRICS_PATH = MODELS_DIR / "metrics.json"
MODEL_ARTIFACT_PATH = MODELS_DIR / "influencer_intel_model.joblib"
AUDITOR_ARTIFACT_PATH = MODELS_DIR / "campaign_auditor_model.joblib"

MONGODB_URI = os.getenv("MONGODB_URI", "").strip()
MONGODB_DB_NAME = os.getenv("MONGODB_DB_NAME", "spend_it_right_ai").strip()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash").strip()

DEFAULT_CORS_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]

raw_origins = os.getenv("CORS_ORIGINS", "")
CORS_ORIGINS = (
    [o.strip() for o in raw_origins.split(",") if o.strip()]
    if raw_origins.strip()
    else DEFAULT_CORS_ORIGINS
)

DEFAULT_BUDGET_INR = 1_000_000
