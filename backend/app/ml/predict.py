"""Reusable prediction API wrapper for the trained Influencer Intel model.

Includes both single-creator prediction and vectorized batch prediction so
evaluating 700+ creators during campaign optimization completes in milliseconds.
"""

from __future__ import annotations

import json
from typing import Any, Optional

import joblib
import numpy as np
import pandas as pd

from app.config import (
    CREATORS_SUMMARY_PATH,
    METRICS_PATH,
    MODEL_ARTIFACT_PATH,
)
from app.ml.train_model import add_log_features


class InfluencerPredictor:
    """Loads saved scikit-learn artifacts once and produces explained predictions."""

    def __init__(self) -> None:
        self._bundle: Optional[dict[str, Any]] = None
        self._creators_df: Optional[pd.DataFrame] = None
        self._category_priors: dict[str, dict[str, float]] = {}
        self._metrics: Optional[dict[str, Any]] = None

    def _ensure_loaded(self) -> None:
        if self._bundle is None:
            if not MODEL_ARTIFACT_PATH.exists():
                raise FileNotFoundError(
                    f"Trained model not found at {MODEL_ARTIFACT_PATH}. "
                    "Run `python -m app.ml.train_model` first."
                )
            self._bundle = joblib.load(MODEL_ARTIFACT_PATH)

        if self._creators_df is None:
            df = pd.read_csv(CREATORS_SUMMARY_PATH)
            self._creators_df = df.set_index("creator_id", drop=False)
            for cat, grp in df.groupby("category"):
                self._category_priors[str(cat)] = {
                    "avg_views": float(grp["avg_views"].mean()),
                    "avg_eng": float(grp["avg_engagement_rate"].mean()),
                }

        if self._metrics is None and METRICS_PATH.exists():
            self._metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))

    def reload(self) -> None:
        self._bundle = None
        self._creators_df = None
        self._metrics = None
        self._ensure_loaded()

    @property
    def model_name(self) -> str:
        self._ensure_loaded()
        return str(self._bundle["best_model_name"])

    def get_metrics(self) -> dict[str, Any]:
        self._ensure_loaded()
        return self._metrics or {}

    def _build_feature_row(
        self,
        row: pd.Series,
        category_override: Optional[str] = None,
        title_length: Optional[int] = None,
        tag_count: Optional[int] = None,
        publish_hour: int = 14,
        publish_dow: int = 5,
    ) -> dict[str, Any]:
        assert self._creators_df is not None
        category = str(category_override or row["category"])
        prior = self._category_priors.get(
            category,
            {
                "avg_views": float(self._creators_df["avg_views"].median()),
                "avg_eng": float(self._creators_df["avg_engagement_rate"].median()),
            },
        )
        prev_avg_3 = float(row["last_3_avg_views"])
        prev_avg_all = float(row["avg_views"])
        momentum = float(np.clip(prev_avg_3 / (prev_avg_all + 1.0), 0.1, 5.0))
        return {
            "prev_avg_views_3": prev_avg_3,
            "prev_median_views_5": float(row["last_5_median_views"]),
            "prev_std_views_5": float(row["last_5_std_views"]),
            "prev_max_views_5": float(row["last_5_max_views"]),
            "prev_min_views_5": float(row["last_5_min_views"]),
            "prev_avg_views_all": prev_avg_all,
            "category_avg_views_prior": prior["avg_views"],
            "prev_avg_engagement_rate": float(row["avg_engagement_rate"]),
            "prev_avg_engagement_rate_3": float(row["last_3_engagement_rate"]),
            "prev_avg_like_ratio": float(row["avg_like_ratio"]),
            "prev_avg_comment_ratio": float(row["avg_comment_ratio"]),
            "prev_post_count": int(row["post_count"]),
            "days_since_prev_post": float(row["posting_cadence_days"]),
            "views_momentum_ratio": momentum,
            "publish_hour": int(publish_hour),
            "publish_dow": int(publish_dow),
            "is_weekend": int(publish_dow >= 5),
            "title_length": int(title_length if title_length is not None else row["avg_title_length"]),
            "tag_count": int(tag_count if tag_count is not None else row["avg_tag_count"]),
            "has_description": 1,
            "category": category,
        }

    def _format_prediction(
        self,
        creator_id: str,
        category: str,
        row: pd.Series,
        pred_log: float,
        low_views: float,
        high_views: float,
        pred_eng_rate: float,
        method: str,
    ) -> dict[str, Any]:
        expected_views = float(np.expm1(max(0.0, pred_log)))
        low_views = min(low_views, expected_views * 0.96)
        high_views = max(high_views, expected_views * 1.04)
        pred_eng_rate = float(np.clip(pred_eng_rate, 0.002, 0.30))
        pred_engagements = expected_views * pred_eng_rate

        prev_avg_all = float(row["avg_views"])
        prev_avg_3 = float(row["last_3_avg_views"])
        momentum = float(np.clip(prev_avg_3 / (prev_avg_all + 1.0), 0.1, 5.0))
        lift_pct = ((expected_views - prev_avg_all) / max(prev_avg_all, 1.0)) * 100.0

        cv = float(row["cv_views"])
        posts = int(row["post_count"])
        post_factor = min(1.0, posts / 20.0)
        stability_factor = float(np.clip(1.0 - (cv * 0.45), 0.25, 0.95))
        conf_score = round(
            float(np.clip((0.45 * post_factor + 0.55 * stability_factor) * 100.0, 25.0, 94.0)),
            1,
        )
        conf_label = "High" if conf_score >= 72 else ("Medium" if conf_score >= 52 else "Low")
        direction = "above" if lift_pct >= 0 else "below"

        explanation = (
            f"{self.model_name} forecasts {expected_views:,.0f} views "
            f"({low_views:,.0f}–{high_views:,.0f} 80% interval), "
            f"{abs(lift_pct):.1f}% {direction} historical avg ({prev_avg_all:,.0f}), "
            f"driven by {posts} prior posts, recent 3-post avg ({prev_avg_3:,.0f}), "
            f"and momentum ratio {momentum:.2f}x. Confidence is {conf_label} ({conf_score:.0f}/100; CV={cv:.2f})."
        )

        return {
            "creator_id": creator_id,
            "category": category,
            "predicted_views": {
                "low": round(low_views, 0),
                "expected": round(expected_views, 0),
                "high": round(high_views, 0),
                "interval_label": f"80% prediction interval ({method.replace('_', ' ')})",
            },
            "predicted_engagement_rate": round(pred_eng_rate, 5),
            "predicted_engagements": round(pred_engagements, 0),
            "historical_avg_views": round(prev_avg_all, 0),
            "lift_vs_history_pct": round(lift_pct, 1),
            "confidence_level": conf_label,
            "confidence_score": conf_score,
            "model_name": self.model_name,
            "explanation": explanation,
            "top_factors": [
                {"factor": "Recent 3-post avg views", "value": round(prev_avg_3, 0)},
                {"factor": "Historical avg views", "value": round(prev_avg_all, 0)},
                {"factor": "Momentum ratio", "value": round(momentum, 2)},
                {"factor": "Historical post count", "value": posts},
                {"factor": "View volatility (CV)", "value": round(cv, 2)},
            ],
            "provenance": "predicted",
        }

    def predict_for_creator(
        self,
        creator_id: str,
        category_override: Optional[str] = None,
        title_length: Optional[int] = None,
        tag_count: Optional[int] = None,
        publish_hour: int = 14,
        publish_dow: int = 5,
    ) -> dict[str, Any]:
        self._ensure_loaded()
        assert self._bundle is not None and self._creators_df is not None

        if creator_id not in self._creators_df.index:
            raise KeyError(f"Creator '{creator_id}' not found in processed dataset.")

        row = self._creators_df.loc[creator_id]
        feat = self._build_feature_row(
            row, category_override, title_length, tag_count, publish_hour, publish_dow
        )
        feat_df = add_log_features(pd.DataFrame([feat]))
        X = feat_df[self._bundle["feature_cols"]]

        pred_log = float(self._bundle["views_model"].predict(X)[0])
        method = self._bundle.get("interval_method", "conformal_residual")
        if method == "quantile_gb":
            low_views = float(np.expm1(max(0.0, float(self._bundle["q10_model"].predict(X)[0]))))
            high_views = float(np.expm1(max(0.0, float(self._bundle["q90_model"].predict(X)[0]))))
        else:
            low_views = float(np.expm1(max(0.0, pred_log + float(self._bundle["q_low_log"]))))
            high_views = float(np.expm1(max(0.0, pred_log + float(self._bundle["q_high_log"]))))
        pred_eng_rate = float(self._bundle["engagement_model"].predict(X)[0])

        return self._format_prediction(
            creator_id=creator_id,
            category=feat["category"],
            row=row,
            pred_log=pred_log,
            low_views=low_views,
            high_views=high_views,
            pred_eng_rate=pred_eng_rate,
            method=method,
        )

    def predict_batch(self, creator_ids: list[str] | None = None) -> dict[str, dict[str, Any]]:
        self._ensure_loaded()
        assert self._bundle is not None and self._creators_df is not None

        df = self._creators_df
        if creator_ids:
            df = df[df["creator_id"].isin(creator_ids)]

        rows_feat = [self._build_feature_row(r) for _, r in df.iterrows()]
        feat_df = add_log_features(pd.DataFrame(rows_feat))
        X = feat_df[self._bundle["feature_cols"]]

        pred_logs = self._bundle["views_model"].predict(X)
        pred_engs = self._bundle["engagement_model"].predict(X)
        method = self._bundle.get("interval_method", "conformal_residual")
        if method == "quantile_gb":
            lows = np.expm1(np.clip(self._bundle["q10_model"].predict(X), 0.0, None))
            highs = np.expm1(np.clip(self._bundle["q90_model"].predict(X), 0.0, None))
        else:
            lows = np.expm1(np.clip(pred_logs + float(self._bundle["q_low_log"]), 0.0, None))
            highs = np.expm1(np.clip(pred_logs + float(self._bundle["q_high_log"]), 0.0, None))

        out: dict[str, dict[str, Any]] = {}
        for i, (cid, row) in enumerate(df.iterrows()):
            out[str(cid)] = self._format_prediction(
                creator_id=str(cid),
                category=str(row["category"]),
                row=row,
                pred_log=float(pred_logs[i]),
                low_views=float(lows[i]),
                high_views=float(highs[i]),
                pred_eng_rate=float(pred_engs[i]),
                method=method,
            )
        return out


predictor = InfluencerPredictor()
