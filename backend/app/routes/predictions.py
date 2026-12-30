"""ML prediction & validation metrics routes."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException

from app.ml.predict import predictor
from app.schemas.influencer import PredictionRequest

router = APIRouter(prefix="/api", tags=["predictions"])


@router.post("/predictions")
def run_prediction(payload: PredictionRequest) -> dict[str, Any]:
    try:
        return predictor.predict_for_creator(
            creator_id=payload.creator_id,
            category_override=payload.category,
            title_length=payload.title_length,
            tag_count=payload.tag_count,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/model/metrics")
def get_model_metrics() -> dict[str, Any]:
    try:
        metrics = predictor.get_metrics()
        if not metrics:
            raise HTTPException(
                status_code=503,
                detail="Model metrics not found. Run training pipeline first.",
            )
        return metrics
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
