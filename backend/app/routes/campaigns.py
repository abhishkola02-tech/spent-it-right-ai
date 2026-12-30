"""Campaign lifecycle, natural-language assistant, comparison, and approval routes."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, HTTPException

from app.agents.campaign_planner import planner
from app.database.connection import repo
from app.schemas.campaign import (
    ApprovalRequest,
    CampaignGoalInput,
    CampaignUpdateRequest,
    ChatCommandRequest,
    CompareRequest,
)
from app.services.nl_parser import parse_chat_command

router = APIRouter(prefix="/api/campaigns", tags=["campaigns"])


def _get_or_404(campaign_id: str) -> dict[str, Any]:
    camp = repo.get(campaign_id)
    if not camp:
        raise HTTPException(status_code=404, detail=f"Campaign '{campaign_id}' not found.")
    return camp


@router.get("")
def list_campaigns() -> dict[str, Any]:
    items = repo.list_all()
    summaries = [
        {
            "id": c["id"],
            "created_at": c["created_at"],
            "updated_at": c["updated_at"],
            "status": c.get("status", "draft"),
            "strategy": c.get("strategy", "balanced"),
            "product": c["brief"]["product"],
            "audience": c["brief"]["audience"],
            "total_budget_inr": c["metrics"]["total_budget_inr"],
            "allocated_budget_inr": c["metrics"]["allocated_budget_inr"],
            "recommended_creator_count": c["metrics"]["recommended_creator_count"],
            "predicted_views_expected": c["metrics"]["predicted_views_expected"],
        }
        for c in items
    ]
    return {"campaigns": summaries, "storage_backend": repo.backend_type}


@router.post("")
def create_campaign(payload: CampaignGoalInput) -> dict[str, Any]:
    try:
        plan = planner.build_plan(
            raw_prompt=payload.raw_prompt,
            budget_inr=payload.budget_inr,
            strategy=payload.strategy,
            included_creators=payload.included_creators,
            excluded_creators=payload.excluded_creators,
        )
        repo.save(plan)
        return plan
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to generate campaign: {exc}") from exc


@router.get("/{campaign_id}")
def get_campaign(campaign_id: str) -> dict[str, Any]:
    return _get_or_404(campaign_id)


@router.patch("/{campaign_id}")
def update_campaign(campaign_id: str, payload: CampaignUpdateRequest) -> dict[str, Any]:
    existing = _get_or_404(campaign_id)
    if existing.get("status") == "approved":
        raise HTTPException(
            status_code=409,
            detail="This campaign is approved and locked. Reopen it as a draft before making edits.",
        )

    included = list(
        payload.included_creators
        if payload.included_creators is not None
        else existing.get("included_creators", [])
    )
    excluded = list(
        payload.excluded_creators
        if payload.excluded_creators is not None
        else existing.get("excluded_creators", [])
    )

    if payload.add_include_creator:
        cid = payload.add_include_creator
        if cid not in included:
            included.append(cid)
        if cid in excluded:
            excluded.remove(cid)
    if payload.remove_include_creator and payload.remove_include_creator in included:
        included.remove(payload.remove_include_creator)
    if payload.add_exclude_creator:
        cid = payload.add_exclude_creator
        if cid not in excluded:
            excluded.append(cid)
        if cid in included:
            included.remove(cid)
    if payload.remove_exclude_creator and payload.remove_exclude_creator in excluded:
        excluded.remove(payload.remove_exclude_creator)

    brief = dict(existing["brief"])
    if payload.product:
        brief["product"] = payload.product
    if payload.audience:
        brief["audience"] = payload.audience
    if payload.objectives:
        brief["objectives"] = payload.objectives
    if payload.budget_inr is not None:
        brief["budget_inr"] = int(payload.budget_inr)

    new_strategy = payload.strategy or existing.get("strategy", "balanced")

    updated = planner.build_plan(
        raw_prompt=brief["raw_prompt"],
        budget_inr=brief["budget_inr"],
        strategy=new_strategy,
        included_creators=included,
        excluded_creators=excluded,
        existing_id=existing["id"],
        existing_created_at=existing["created_at"],
        existing_chat=existing.get("chat_history", []),
        brief_override=brief,
    )
    repo.save(updated)
    return updated


@router.post("/{campaign_id}/chat")
def chat_with_campaign(campaign_id: str, payload: ChatCommandRequest) -> dict[str, Any]:
    existing = _get_or_404(campaign_id)
    parsed = parse_chat_command(payload.message)
    if existing.get("status") == "approved" and parsed.get("is_mutation"):
        raise HTTPException(
            status_code=409,
            detail="This campaign is approved and locked. Reopen it as a draft to apply changes (read-only questions still work).",
        )
    updated = planner.apply_chat_command(existing, payload.message)
    repo.save(updated)
    return updated


@router.post("/{campaign_id}/reopen")
def reopen_campaign(campaign_id: str) -> dict[str, Any]:
    existing = _get_or_404(campaign_id)
    updated = dict(existing)
    updated["status"] = "draft"
    updated["approved_at"] = None
    updated["approved_by"] = None
    updated["approval_notes"] = None
    updated["updated_at"] = datetime.now(timezone.utc).isoformat()
    repo.save(updated)
    return updated


@router.post("/{campaign_id}/compare")
def compare_campaign_plans(campaign_id: str, payload: CompareRequest) -> dict[str, Any]:
    existing = _get_or_404(campaign_id)
    budget_a = payload.budget_a or existing["metrics"]["total_budget_inr"]
    strategy_a = payload.strategy_a or existing["strategy"]

    plan_a = planner.build_plan(
        raw_prompt=existing["brief"]["raw_prompt"],
        budget_inr=budget_a,
        strategy=strategy_a,
        included_creators=existing.get("included_creators", []),
        excluded_creators=existing.get("excluded_creators", []),
        brief_override=dict(existing["brief"]),
    )
    plan_b = planner.build_plan(
        raw_prompt=existing["brief"]["raw_prompt"],
        budget_inr=payload.budget_b,
        strategy=payload.strategy_b,
        included_creators=existing.get("included_creators", []),
        excluded_creators=existing.get("excluded_creators", []),
        brief_override=dict(existing["brief"]),
    )

    ma, mb = plan_a["metrics"], plan_b["metrics"]
    ids_a = {c["creator_id"] for c in plan_a["recommendations"]}
    ids_b = {c["creator_id"] for c in plan_b["recommendations"]}

    return {
        "plan_a": {
            "label": f"₹{budget_a:,} · {strategy_a.replace('_', ' ').title()}",
            "budget_inr": budget_a,
            "strategy": strategy_a,
            "metrics": ma,
            "creators": [
                {
                    "creator_id": c["creator_id"],
                    "category": c["category"],
                    "allocated_budget_inr": c["allocated_budget_inr"],
                    "predicted_views": c["predicted_views"]["expected"],
                    "predicted_engagement_rate": c["predicted_engagement_rate"],
                    "audit_status": c["audit_status"],
                    "audit_score": c["audit_score"],
                }
                for c in plan_a["recommendations"]
            ],
        },
        "plan_b": {
            "label": f"₹{payload.budget_b:,} · {payload.strategy_b.replace('_', ' ').title()}",
            "budget_inr": payload.budget_b,
            "strategy": payload.strategy_b,
            "metrics": mb,
            "creators": [
                {
                    "creator_id": c["creator_id"],
                    "category": c["category"],
                    "allocated_budget_inr": c["allocated_budget_inr"],
                    "predicted_views": c["predicted_views"]["expected"],
                    "predicted_engagement_rate": c["predicted_engagement_rate"],
                    "audit_status": c["audit_status"],
                    "audit_score": c["audit_score"],
                }
                for c in plan_b["recommendations"]
            ],
        },
        "deltas": {
            "budget_delta_inr": mb["allocated_budget_inr"] - ma["allocated_budget_inr"],
            "views_delta": round(mb["predicted_views_expected"] - ma["predicted_views_expected"], 0),
            "engagements_delta": round(mb["predicted_engagements"] - ma["predicted_engagements"], 0),
            "cpm_delta_inr": round(mb["blended_cpm_inr"] - ma["blended_cpm_inr"], 1),
            "audit_delta": round(mb["avg_audit_score"] - ma["avg_audit_score"], 1),
            "shared_creators": sorted(ids_a & ids_b),
            "only_in_a": sorted(ids_a - ids_b),
            "only_in_b": sorted(ids_b - ids_a),
        },
    }


@router.post("/{campaign_id}/approve")
def approve_campaign(campaign_id: str, payload: ApprovalRequest) -> dict[str, Any]:
    existing = _get_or_404(campaign_id)
    if not payload.acknowledged_disclaimers:
        raise HTTPException(
            status_code=400,
            detail="Please acknowledge data transparency disclaimers before approving.",
        )
    updated = dict(existing)
    updated["status"] = "approved"
    updated["approved_at"] = datetime.now(timezone.utc).isoformat()
    updated["approved_by"] = payload.approved_by.strip() or "Brand Manager"
    updated["approval_notes"] = payload.notes.strip()
    updated["updated_at"] = updated["approved_at"]
    repo.save(updated)
    return updated


@router.delete("/{campaign_id}")
def delete_campaign(campaign_id: str) -> dict[str, Any]:
    ok = repo.delete(campaign_id)
    if not ok:
        raise HTTPException(status_code=404, detail=f"Campaign '{campaign_id}' not found.")
    return {"deleted": True, "id": campaign_id}
