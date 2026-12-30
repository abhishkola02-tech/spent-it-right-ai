"""Agent 2: Influencer Intel.

Runs the trained scikit-learn regression models on every anonymized creator
to forecast future views, expected engagements, 80% prediction intervals,
confidence scores, and plain-English explanations.
"""

from __future__ import annotations

from typing import Any

import pandas as pd

from app.config import CREATORS_SUMMARY_PATH
from app.ml.predict import predictor


class InfluencerIntelAgent:
    """ML-backed creator performance forecasting agent."""

    def __init__(self) -> None:
        self._creators_df: pd.DataFrame | None = None
        self._all_cache: dict[str, dict[str, Any]] | None = None

    def _ensure_loaded(self) -> None:
        if self._creators_df is None:
            self._creators_df = pd.read_csv(CREATORS_SUMMARY_PATH)

    def invalidate_cache(self) -> None:
        self._all_cache = None

    def evaluate_all(self, creator_ids: list[str] | None = None) -> dict[str, Any]:
        self._ensure_loaded()
        assert self._creators_df is not None

        if creator_ids:
            predictions = predictor.predict_batch(creator_ids)
        else:
            if self._all_cache is None:
                self._all_cache = predictor.predict_batch(None)
            predictions = self._all_cache

        metrics = predictor.get_metrics()
        ic = metrics.get("interval_calibration", {})
        best_m = metrics.get("models", {}).get(predictor.model_name, {})
        imp = metrics.get("comparison_vs_recent_avg", {})

        avg_conf = (
            sum(p["confidence_score"] for p in predictions.values()) / max(len(predictions), 1)
        )

        return {
            "agent_id": "influencer_intel",
            "agent_name": "Influencer Intel",
            "status": "completed",
            "headline": f"Forecasted {len(predictions)} creators via {predictor.model_name}",
            "details": (
                f"Chronological test log-R²={best_m.get('log_r2', 'N/A')}, "
                f"MAE={best_m.get('mae', 0):,.0f} views, "
                f"80% interval empirical coverage={ic.get('chosen_empirical_coverage_pct', 'N/A')}%. "
                f"Average creator prediction confidence: {avg_conf:.0f}/100."
            ),
            "key_metrics": {
                "model": predictor.model_name,
                "creators_scored": len(predictions),
                "test_log_r2": best_m.get("log_r2", "N/A"),
                "interval_coverage": f"{ic.get('chosen_empirical_coverage_pct', 'N/A')}%",
                "vs_recent_avg_log_rmse": f"{imp.get('log_rmse_improvement_pct', 0):+.1f}%",
            },
            "predictions": predictions,
            "provenance": "predicted",
        }


influencer_intel = InfluencerIntelAgent()
