"""Anonymized creator roster and historical observed post series routes."""

from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, HTTPException, Query

from app.agents.campaign_auditor import campaign_auditor
from app.agents.campaign_planner import planner
from app.ml.predict import predictor

router = APIRouter(prefix="/api/influencers", tags=["influencers"])


@router.get("")
def list_influencers(
    category: Optional[str] = Query(default=None),
    limit: int = Query(default=40, ge=1, le=200),
) -> dict[str, Any]:
    df = planner.get_creator_roster()
    if category:
        df = df[df["category"].str.lower() == category.lower()]
    df = df.head(limit)

    items = []
    for _, r in df.iterrows():
        items.append({
            "creator_id": str(r["creator_id"]),
            "display_label": str(r["display_label"]),
            "category": str(r["category"]),
            "post_count": int(r["post_count"]),
            "avg_views": round(float(r["avg_views"]), 0),
            "median_views": round(float(r["median_views"]), 0),
            "avg_engagement_rate": round(float(r["avg_engagement_rate"]), 5),
            "simulated_price_inr": int(r["simulated_price_inr"]),
            "follower_proxy": int(r["follower_proxy"]),
            "first_post_date": str(r["first_post_date"]),
            "last_post_date": str(r["last_post_date"]),
            "provenance": "observed (pricing & follower proxy simulated)",
        })
    return {
        "total_available": int(len(planner.get_creator_roster())),
        "returned": len(items),
        "creators": items,
    }


@router.get("/{creator_id}")
def get_influencer_detail(creator_id: str) -> dict[str, Any]:
    df = planner.get_creator_roster()
    match = df[df["creator_id"] == creator_id]
    if match.empty:
        raise HTTPException(status_code=404, detail=f"Creator '{creator_id}' not found.")
    r = match.iloc[0]
    pred = predictor.predict_for_creator(creator_id)
    audit = campaign_auditor.audit_creator(creator_id)
    history = planner.get_creator_history(creator_id)
    return {
        "creator_id": creator_id,
        "display_label": str(r["display_label"]),
        "category": str(r["category"]),
        "post_count": int(r["post_count"]),
        "avg_views": round(float(r["avg_views"]), 0),
        "median_views": round(float(r["median_views"]), 0),
        "avg_engagement_rate": round(float(r["avg_engagement_rate"]), 5),
        "simulated_price_inr": int(r["simulated_price_inr"]),
        "follower_proxy": int(r["follower_proxy"]),
        "prediction": pred,
        "audit": audit,
        "recent_posts": history,
    }
