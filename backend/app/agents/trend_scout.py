"""Agent 1: Trend Scout.

Analyzes real observed historical category time-series from the processed dataset,
computes explainable linear trend slopes & growth rates, forecasts near-term
category interest, and matches topics to the brand's campaign brief.
Zero invented trend statistics.
"""

from __future__ import annotations

import json
from typing import Any, Optional

import numpy as np
import pandas as pd

from app.config import CATEGORY_TRENDS_PATH, PROCESSED_DATA_DIR

KEYWORDS_PATH = PROCESSED_DATA_DIR / "category_keywords.json"

# Transparent domain-to-YouTube-category affinity mapping for campaign matching
DOMAIN_CATEGORY_MAP: dict[str, dict[str, float]] = {
    "sunscreen": {
        "Howto & Style": 1.0,
        "People & Blogs": 0.85,
        "Entertainment": 0.65,
        "Comedy": 0.72,
        "Travel & Events": 0.82,
        "Sports": 0.70,
        "Education": 0.55,
        "Science & Technology": 0.48,
        "Music": 0.52,
        "Film & Animation": 0.45,
        "News & Politics": 0.25,
    },
    "skincare": {
        "Howto & Style": 1.0,
        "People & Blogs": 0.85,
        "Travel & Events": 0.72,
        "Comedy": 0.62,
        "Entertainment": 0.65,
        "Education": 0.55,
        "Sports": 0.58,
    },
    "beauty": {
        "Howto & Style": 1.0,
        "People & Blogs": 0.85,
        "Entertainment": 0.70,
        "Film & Animation": 0.58,
    },
    "college": {
        "Comedy": 0.90,
        "Entertainment": 0.80,
        "People & Blogs": 0.85,
        "Howto & Style": 0.88,
        "Education": 0.82,
        "Science & Technology": 0.78,
        "Music": 0.72,
        "Gaming": 0.80,
        "Sports": 0.75,
        "Travel & Events": 0.72,
    },
    "tech": {
        "Science & Technology": 1.0,
        "Education": 0.80,
        "Gaming": 0.78,
        "People & Blogs": 0.65,
        "Entertainment": 0.55,
    },
    "fitness": {
        "Sports": 1.0,
        "Howto & Style": 0.82,
        "People & Blogs": 0.78,
        "Education": 0.65,
        "Travel & Events": 0.62,
    },
    "food": {
        "Howto & Style": 0.88,
        "People & Blogs": 0.86,
        "Travel & Events": 0.80,
        "Entertainment": 0.68,
        "Comedy": 0.65,
    },
    "fashion": {
        "Howto & Style": 1.0,
        "People & Blogs": 0.86,
        "Entertainment": 0.72,
        "Music": 0.68,
        "Travel & Events": 0.65,
    },
    "education": {
        "Education": 1.0,
        "Science & Technology": 0.85,
        "People & Blogs": 0.72,
        "Comedy": 0.55,
    },
}


class TrendScoutAgent:
    """Explainable time-series trend analyzer over observed category history."""

    def __init__(self) -> None:
        self._trends_df: Optional[pd.DataFrame] = None
        self._keywords: dict[str, list[str]] = {}

    def _ensure_loaded(self) -> None:
        if self._trends_df is None:
            if not CATEGORY_TRENDS_PATH.exists():
                raise FileNotFoundError(
                    f"Trend data missing at {CATEGORY_TRENDS_PATH}. Run prepare_data.py first."
                )
            self._trends_df = pd.read_csv(CATEGORY_TRENDS_PATH)
        if not self._keywords and KEYWORDS_PATH.exists():
            self._keywords = json.loads(KEYWORDS_PATH.read_text(encoding="utf-8"))

    def _compute_relevance(
        self, category: str, query_text: str, category_keywords: list[str]
    ) -> float:
        low = query_text.lower()
        scores: list[float] = []

        for trigger, cmap in DOMAIN_CATEGORY_MAP.items():
            if trigger in low:
                scores.append(cmap.get(category, 0.40))

        # Direct keyword overlap with real observed category topic tokens
        kw_hits = sum(1 for kw in category_keywords if kw in low or (len(kw) >= 4 and kw[:4] in low))
        if kw_hits > 0:
            scores.append(min(1.0, 0.55 + kw_hits * 0.15))

        if category.lower().split("&")[0].strip() in low:
            scores.append(0.95)

        if not scores:
            return 0.55  # neutral baseline when prompt has no specific niche keyword
        return float(np.clip(np.mean(scores), 0.25, 1.0))

    def analyze(self, brief_text: str, top_k: int = 8) -> dict[str, Any]:
        self._ensure_loaded()
        assert self._trends_df is not None

        # Use months that have broad cross-category activity (exclude sparse tail months)
        month_totals = self._trends_df.groupby("year_month")["post_count"].sum()
        active_months = sorted(month_totals[month_totals >= 100].index.tolist())
        df = self._trends_df[self._trends_df["year_month"].isin(active_months)].copy()
        if df.empty:
            df = self._trends_df.copy()

        topics: list[dict[str, Any]] = []
        relevance_by_category: dict[str, float] = {}

        for cat, grp in df.groupby("category"):
            grp = grp.sort_values("year_month")
            post_total = int(grp["post_count"].sum())
            if post_total < 25:
                continue

            months = grp["year_month"].tolist()
            avg_views = grp["avg_views"].astype(float).values
            total_views = int(grp["total_views"].sum())
            x = np.arange(len(months), dtype=float)

            # Simple explainable OLS trend line over monthly average views
            if len(x) >= 2:
                slope, intercept = np.polyfit(x, avg_views, 1)
                mean_y = float(np.mean(avg_views)) + 1.0
                # Normalized monthly growth rate
                growth_pct = float(np.clip((slope / mean_y) * 100.0, -55.0, 85.0))
                forecast_next = max(0.0, float(slope * len(x) + intercept))
                last_val = float(avg_views[-1]) + 1.0
                forecast_growth_pct = float(
                    np.clip(((forecast_next - last_val) / last_val) * 100.0, -45.0, 75.0)
                )
            else:
                slope = 0.0
                growth_pct = 0.0
                forecast_next = float(avg_views[-1])
                forecast_growth_pct = 0.0

            if growth_pct >= 4.0:
                status = "Growing"
            elif growth_pct <= -4.0:
                status = "Declining"
            else:
                status = "Stable"

            kws = self._keywords.get(str(cat), [])
            rel = self._compute_relevance(str(cat), brief_text, kws)
            relevance_by_category[str(cat)] = round(rel, 3)

            if rel >= 0.78:
                rel_label = "High"
            elif rel >= 0.56:
                rel_label = "Medium"
            else:
                rel_label = "Low"

            series = [
                {
                    "month": str(r["year_month"]),
                    "post_count": int(r["post_count"]),
                    "avg_views": round(float(r["avg_views"]), 0),
                    "total_views": int(r["total_views"]),
                    "is_forecast": False,
                }
                for _, r in grp.iterrows()
            ]
            # Append 1 honest OLS forecast point labeled explicitly
            if len(months) >= 2:
                series.append({
                    "month": "Forecast +1m",
                    "post_count": int(round(float(grp["post_count"].tail(2).mean()))),
                    "avg_views": round(forecast_next, 0),
                    "total_views": int(round(forecast_next * float(grp["post_count"].tail(2).mean()))),
                    "is_forecast": True,
                })

            explanation = (
                f"{cat} averaged {float(np.mean(avg_views)):,.0f} views/video across "
                f"{post_total:,} observed videos ({months[0]} to {months[-1]}). "
                f"Linear trend slope indicates {status.lower()} momentum "
                f"({growth_pct:+.1f}%/month; OLS next-period estimate {forecast_next:,.0f} avg views). "
                f"Campaign relevance is {rel_label} ({rel*100:.0f}%)."
            )

            topics.append({
                "category": str(cat),
                "trend_status": status,
                "historical_post_count": post_total,
                "total_observed_views": total_views,
                "growth_rate_pct": round(growth_pct, 1),
                "forecast_next_period_growth_pct": round(forecast_growth_pct, 1),
                "forecast_monthly_views_avg": round(forecast_next, 0),
                "campaign_relevance": rel_label,
                "relevance_score": round(rel * 100.0, 1),
                "top_keywords": kws[:6],
                "explanation": explanation,
                "series": series,
                "provenance": "observed+forecast",
            })

        # Rank by combined campaign relevance & observed growth
        topics.sort(
            key=lambda t: (t["relevance_score"] * 0.72) + (max(-15, min(25, t["growth_rate_pct"])) * 1.1),
            reverse=True,
        )

        growing_count = sum(1 for t in topics if t["trend_status"] == "Growing")
        top_topic = topics[0] if topics else None

        return {
            "agent_id": "trend_scout",
            "agent_name": "Trend Scout",
            "status": "completed",
            "headline": (
                f"Top match: {top_topic['category']} ({top_topic['trend_status']}, {top_topic['campaign_relevance']} relevance)"
                if top_topic
                else "No trend topics found"
            ),
            "details": (
                f"Analyzed {len(topics)} observed content categories across {len(active_months)} active months "
                f"using OLS time-series trend estimation. {growing_count} categories show growing momentum."
            ),
            "key_metrics": {
                "categories_analyzed": len(topics),
                "growing_categories": growing_count,
                "top_category": top_topic["category"] if top_topic else "N/A",
                "top_growth_pct": f"{top_topic['growth_rate_pct']:+.1f}%" if top_topic else "0%",
            },
            "topics": topics[:top_k],
            "relevance_by_category": relevance_by_category,
            "provenance": "observed+forecast",
        }


trend_scout = TrendScoutAgent()
