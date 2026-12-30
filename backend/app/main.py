"""FastAPI application entry point for Spend It Right AI."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import (
    AUDITOR_ARTIFACT_PATH,
    CORS_ORIGINS,
    CREATORS_SUMMARY_PATH,
    GEMINI_API_KEY,
    METRICS_PATH,
    MODEL_ARTIFACT_PATH,
)
from app.database.connection import repo
from app.routes import agents, campaigns, influencers, predictions

FRONTEND_DIST_DIR = Path(__file__).resolve().parents[2] / "frontend" / "dist"

app = FastAPI(
    title="Spend It Right AI API",
    description=(
        "AI-Native Influencer Campaign Planning & Budget Optimization Platform "
        "powered by Trend Scout, Influencer Intel (scikit-learn), and Campaign Auditor "
        "(Isolation Forest)."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(campaigns.router)
app.include_router(influencers.router)
app.include_router(predictions.router)
app.include_router(agents.router)


@app.get("/health")
def health_check() -> dict[str, object]:
    return {
        "status": "ok",
        "single_server_ui": (FRONTEND_DIST_DIR / "index.html").exists(),
        "storage_backend": repo.backend_type,
        "dataset_ready": CREATORS_SUMMARY_PATH.exists(),
        "ml_model_ready": MODEL_ARTIFACT_PATH.exists(),
        "auditor_ready": AUDITOR_ARTIFACT_PATH.exists(),
        "metrics_ready": METRICS_PATH.exists(),
        "llm_enhanced_mode": bool(GEMINI_API_KEY),
    }


if FRONTEND_DIST_DIR.exists():
    assets_dir = FRONTEND_DIST_DIR / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str):
        first_segment = full_path.split("/", 1)[0]
        if first_segment in {"api", "docs", "redoc", "openapi.json", "health"}:
            raise HTTPException(status_code=404, detail="Not found")
        candidate = (FRONTEND_DIST_DIR / full_path).resolve()
        if (
            full_path
            and candidate.is_file()
            and str(candidate).startswith(str(FRONTEND_DIST_DIR.resolve()))
        ):
            return FileResponse(str(candidate))
        index_file = FRONTEND_DIST_DIR / "index.html"
        if index_file.exists():
            return FileResponse(str(index_file))
        raise HTTPException(status_code=404, detail="Frontend build not found.")
else:
    @app.get("/")
    def root() -> dict[str, str]:
        return {
            "service": "Spend It Right AI API",
            "docs": "/docs",
            "health": "/health",
        }
