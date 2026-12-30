"""Direct agent execution routes for inspecting Trend Scout, Influencer Intel, and Campaign Auditor."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException

from app.agents.campaign_auditor import campaign_auditor
from app.agents.influencer_intel import influencer_intel
from app.agents.trend_scout import trend_scout
from app.schemas.campaign import AgentRunRequest

router = APIRouter(prefix="/api/agents", tags=["agents"])


@router.post("/run")
def run_agents(payload: AgentRunRequest) -> dict[str, Any]:
    try:
        out: dict[str, Any] = {}
        trend = None
        if payload.agent in ("all", "trend_scout"):
            trend = trend_scout.analyze(payload.raw_prompt, top_k=8)
            out["trend_scout"] = trend
        if payload.agent in ("all", "influencer_intel"):
            intel = influencer_intel.evaluate_all()
            # Keep payload concise when inspecting directly
            sample_preds = list(intel["predictions"].values())[:15]
            out["influencer_intel"] = {
                **{k: v for k, v in intel.items() if k != "predictions"},
                "sample_predictions": sample_preds,
                "total_predictions": len(intel["predictions"]),
            }
        if payload.agent in ("all", "campaign_auditor"):
            rel_map = (
                trend["relevance_by_category"]
                if trend is not None
                else trend_scout.analyze(payload.raw_prompt, top_k=8)["relevance_by_category"]
            )
            audit = campaign_auditor.audit_all(rel_map, payload.raw_prompt)
            sample_audits = list(audit["audits"].values())[:15]
            out["campaign_auditor"] = {
                **{k: v for k, v in audit.items() if k != "audits"},
                "sample_audits": sample_audits,
                "total_audits": len(audit["audits"]),
            }
        return out
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
