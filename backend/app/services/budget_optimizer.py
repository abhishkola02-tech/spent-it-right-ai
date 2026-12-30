"""Transparent constrained budget optimization engine.

Guarantees:
1. Total allocated budget NEVER exceeds total_budget_inr.
2. Flagged creators are excluded from automatic allocation (unless explicitly pinned by user).
3. Respects user include/exclude controls.
4. Scores creators using fair, ROI-aware expected value per rupee (views/INR & engagements/INR)
   combined with Trend Scout relevance and Campaign Auditor trustworthiness.
5. Supports 5 explainable strategies: balanced, max_reach, max_engagement, low_risk, affordable.
6. Benchmarks honestly against a Most-Followed-Creators Baseline using the exact same budget & simulated prices.
"""

from __future__ import annotations

from typing import Any

import numpy as np


def _strategy_weights(strategy: str) -> dict[str, float]:
    return {
        "balanced": {"v_roi": 0.36, "e_roi": 0.24, "trend": 0.16, "audit": 0.24, "diversify_cap": 5},
        "max_reach": {"v_roi": 0.66, "e_roi": 0.08, "trend": 0.12, "audit": 0.14, "diversify_cap": 8},
        "max_engagement": {"v_roi": 0.14, "e_roi": 0.56, "trend": 0.12, "audit": 0.18, "diversify_cap": 6},
        "low_risk": {"v_roi": 0.30, "e_roi": 0.22, "trend": 0.16, "audit": 0.32, "diversify_cap": 6},
        "affordable": {"v_roi": 0.34, "e_roi": 0.28, "trend": 0.18, "audit": 0.20, "diversify_cap": 4},
    }.get(
        strategy,
        {"v_roi": 0.36, "e_roi": 0.24, "trend": 0.16, "audit": 0.24, "diversify_cap": 5},
    )


def optimize_budget(
    candidates: list[dict[str, Any]],
    budget_inr: int,
    strategy: str = "balanced",
    included_creators: list[str] | None = None,
    excluded_creators: list[str] | None = None,
) -> dict[str, Any]:
    """Select an optimal portfolio of creators within the strict budget cap."""
    included = set(included_creators or [])
    excluded = set(excluded_creators or [])
    weights = _strategy_weights(strategy)

    # Use robust p95 scaling on ROI metrics (predicted views/INR & engagements/INR)
    # so single viral outliers never squash all normal high-performing creators.
    v_rois = [
        c["predicted_views"]["expected"] / max(float(c["simulated_price_inr"]) / 100_000.0, 0.1)
        for c in candidates
    ]
    e_rois = [
        c["predicted_engagements"] / max(float(c["simulated_price_inr"]) / 100_000.0, 0.1)
        for c in candidates
    ]
    v_p95 = float(np.percentile(v_rois, 95)) if v_rois else 1.0
    e_p95 = float(np.percentile(e_rois, 95)) if e_rois else 1.0
    v_scale = max(v_p95, 1.0)
    e_scale = max(e_p95, 1.0)

    scored: list[dict[str, Any]] = []
    for raw, v_roi, e_roi in zip(candidates, v_rois, e_rois):
        c = dict(raw)
        cid = c["creator_id"]
        price = int(c["simulated_price_inr"])

        # Smooth log-compressed normalization in [0, 1] preserves ordering among strong performers
        v_norm = float(np.clip(np.log1p(v_roi) / np.log1p(v_scale * 1.15), 0.0, 1.0))
        e_norm = float(np.clip(np.log1p(e_roi) / np.log1p(e_scale * 1.15), 0.0, 1.0))
        t_norm = float(np.clip(c["trend_relevance_score"] / 100.0, 0.0, 1.0))
        a_norm = float(np.clip(c["audit_score"] / 100.0, 0.0, 1.0))

        # Explicit multi-agent conflict penalty when strong reach meets audit risk
        conflict_penalty = 0.0
        if c["audit_status"] == "Flagged":
            conflict_penalty = 0.35
        elif c["audit_status"] == "Needs Review":
            conflict_penalty = 0.14

        raw_score = (
            weights["v_roi"] * v_norm
            + weights["e_roi"] * e_norm
            + weights["trend"] * t_norm
            + weights["audit"] * a_norm
        )
        final_score = float(np.clip((raw_score - conflict_penalty) * 100.0, 1.0, 100.0))

        # For affordable strategy, modestly favor creators under ₹2.2L so more partners fit
        rank_value = final_score
        if strategy == "affordable" and price > 220_000:
            rank_value *= 0.82
        elif strategy == "affordable" and price <= 150_000:
            rank_value *= 1.06

        # Blend expected value per rupee (rank_value already captures ROI!)
        c["combined_score"] = round(final_score, 1)
        c["_rank_value"] = float(rank_value)
        c["is_pinned"] = cid in included
        c["is_excluded_by_user"] = cid in excluded
        c["selected"] = False
        c["allocated_budget_inr"] = 0
        c["exclusion_reason"] = None
        scored.append(c)

    remaining = int(budget_inr)
    selected_ids: set[str] = set()

    # Step 1: Honor explicit user-pinned creators first (strictly respecting budget!)
    pinned_list = sorted(
        [c for c in scored if c["is_pinned"] and not c["is_excluded_by_user"]],
        key=lambda x: -x["combined_score"],
    )
    for c in pinned_list:
        price = int(c["simulated_price_inr"])
        if price <= remaining:
            c["selected"] = True
            c["allocated_budget_inr"] = price
            remaining -= price
            selected_ids.add(c["creator_id"])
        else:
            c["exclusion_reason"] = (
                f"Pinned creator fee (₹{price:,}) exceeds remaining budget (₹{remaining:,})."
            )

    # Step 2: Select eligible creators ranked by ROI-adjusted composite score
    eligible = [
        c for c in scored
        if c["creator_id"] not in selected_ids
        and not c["is_excluded_by_user"]
        and c["audit_status"] != "Flagged"
    ]
    if strategy == "low_risk":
        eligible = [c for c in eligible if c["audit_status"] == "Low Risk"]

    eligible.sort(key=lambda x: (-x["_rank_value"], -x["combined_score"], x["cost_per_thousand_predicted_views"]))

    cat_counts: dict[str, int] = {}
    for c in scored:
        if c["selected"]:
            cat_counts[c["category"]] = cat_counts.get(c["category"], 0) + 1

    cap = int(weights["diversify_cap"])
    for c in eligible:
        price = int(c["simulated_price_inr"])
        if price <= remaining and cat_counts.get(c["category"], 0) < cap:
            c["selected"] = True
            c["allocated_budget_inr"] = price
            remaining -= price
            selected_ids.add(c["creator_id"])
            cat_counts[c["category"]] = cat_counts.get(c["category"], 0) + 1

    # Second pass: pack remaining budget if high-scoring creators still fit
    for c in eligible:
        if c["creator_id"] in selected_ids:
            continue
        price = int(c["simulated_price_inr"])
        if price <= remaining:
            c["selected"] = True
            c["allocated_budget_inr"] = price
            remaining -= price
            selected_ids.add(c["creator_id"])

    # Assign clear explanations
    for c in scored:
        if c["selected"]:
            c["selection_reason"] = _build_selection_reason(c, strategy)
        elif c["exclusion_reason"] is None:
            if c["is_excluded_by_user"]:
                c["exclusion_reason"] = "Removed manually by campaign manager."
            elif c["audit_status"] == "Flagged":
                c["exclusion_reason"] = (
                    f"Excluded automatically by Campaign Auditor (score {c['audit_score']:.0f}/100, Flagged). "
                    "Indicators require human review before spending budget."
                )
            elif strategy == "low_risk" and c["audit_status"] != "Low Risk":
                c["exclusion_reason"] = (
                    f"Filtered out under Low Risk strategy (audit status: {c['audit_status']})."
                )
            elif int(c["simulated_price_inr"]) > remaining:
                c["exclusion_reason"] = (
                    f"Simulated fee (₹{c['simulated_price_inr']:,}) exceeds remaining budget (₹{remaining:,})."
                )
            else:
                c["exclusion_reason"] = (
                    f"Lower value-per-rupee score ({c['combined_score']:.1f}/100) than selected creators."
                )
            c["selection_reason"] = c["exclusion_reason"]

    selected = sorted(
        [c for c in scored if c["selected"]],
        key=lambda x: (-x["combined_score"], -x["allocated_budget_inr"]),
    )
    rejected = sorted(
        [c for c in scored if not c["selected"]],
        key=lambda x: (-x["combined_score"], x["simulated_price_inr"]),
    )

    for c in selected + rejected:
        c.pop("_rank_value", None)

    allocated_total = int(sum(c["allocated_budget_inr"] for c in selected))
    assert allocated_total <= budget_inr, (
        f"Budget constraint violated: {allocated_total} > {budget_inr}"
    )

    pred_low = float(sum(c["predicted_views"]["low"] for c in selected))
    pred_exp = float(sum(c["predicted_views"]["expected"] for c in selected))
    pred_high = float(sum(c["predicted_views"]["high"] for c in selected))
    pred_eng = float(sum(c["predicted_engagements"] for c in selected))
    blended_er = (pred_eng / pred_exp) if pred_exp > 0 else 0.0
    avg_audit = float(np.mean([c["audit_score"] for c in selected])) if selected else 0.0
    avg_conf = float(np.mean([c["confidence_score"] for c in selected])) if selected else 0.0
    conf_label = "High" if avg_conf >= 72 else ("Medium" if avg_conf >= 52 else "Low")
    audit_warnings = sum(1 for c in selected if c["audit_status"] != "Low Risk")
    flagged_excluded = sum(1 for c in rejected if c["audit_status"] == "Flagged")
    blended_cpm = (allocated_total / (pred_exp / 1000.0)) if pred_exp > 0 else 0.0

    # Campaign-level Baseline: Most-Followed-Creators under EXACT same budget & simulated prices
    baseline_pool = sorted(
        scored, key=lambda x: (-x["follower_proxy"], x["simulated_price_inr"])
    )
    b_rem = int(budget_inr)
    b_selected = []
    for c in baseline_pool:
        p = int(c["simulated_price_inr"])
        if p <= b_rem:
            b_selected.append(c)
            b_rem -= p
    b_used = int(sum(c["simulated_price_inr"] for c in b_selected))
    b_views = float(sum(c["predicted_views"]["expected"] for c in b_selected))
    b_eng = float(sum(c["predicted_engagements"] for c in b_selected))
    b_audit = float(np.mean([c["audit_score"] for c in b_selected])) if b_selected else 0.0

    views_delta_pct = ((pred_exp - b_views) / max(b_views, 1.0)) * 100.0
    eng_delta_pct = ((pred_eng - b_eng) / max(b_eng, 1.0)) * 100.0
    audit_delta = avg_audit - b_audit

    b_summary = (
        f"Under the same ₹{budget_inr:,} budget and simulated prices, the AI plan delivers "
        f"{views_delta_pct:+.1f}% expected views, {eng_delta_pct:+.1f}% expected engagements, "
        f"and {audit_delta:+.1f} audit-score points vs. simply buying the most-followed creators."
    )

    return {
        "selected": selected,
        "rejected": rejected,
        "metrics": {
            "total_budget_inr": int(budget_inr),
            "allocated_budget_inr": allocated_total,
            "remaining_budget_inr": int(budget_inr - allocated_total),
            "utilization_pct": round((allocated_total / max(budget_inr, 1)) * 100.0, 1),
            "predicted_views_low": round(pred_low, 0),
            "predicted_views_expected": round(pred_exp, 0),
            "predicted_views_high": round(pred_high, 0),
            "predicted_engagements": round(pred_eng, 0),
            "blended_engagement_rate": round(blended_er, 5),
            "recommended_creator_count": len(selected),
            "audit_warning_count": audit_warnings,
            "flagged_excluded_count": flagged_excluded,
            "avg_audit_score": round(avg_audit, 1),
            "avg_confidence_score": round(avg_conf, 1),
            "confidence_label": conf_label,
            "blended_cpm_inr": round(blended_cpm, 1),
        },
        "baseline_comparison": {
            "baseline_name": "Most-Followed-Creators Baseline (Simulated Audience Proxy)",
            "baseline_budget_used_inr": b_used,
            "baseline_predicted_views": round(b_views, 0),
            "baseline_predicted_engagements": round(b_eng, 0),
            "baseline_avg_audit_score": round(b_audit, 1),
            "baseline_creators": [c["creator_id"] for c in b_selected],
            "ai_budget_used_inr": allocated_total,
            "ai_predicted_views": round(pred_exp, 0),
            "ai_predicted_engagements": round(pred_eng, 0),
            "ai_avg_audit_score": round(avg_audit, 1),
            "views_delta_pct": round(views_delta_pct, 1),
            "engagements_delta_pct": round(eng_delta_pct, 1),
            "audit_delta_points": round(audit_delta, 1),
            "summary": b_summary,
        },
    }


def _build_selection_reason(c: dict[str, Any], strategy: str) -> str:
    strategy_label = strategy.replace("_", " ").title()
    parts = [
        f"Selected under {strategy_label} strategy (ROI score {c['combined_score']:.1f}/100).",
        f"Forecasts {c['predicted_views']['expected']:,.0f} views at {c['predicted_engagement_rate']*100:.2f}% ER",
        f"(₹{c['cost_per_thousand_predicted_views']:,.0f} simulated CPM).",
        f"Trend fit {c['trend_relevance_score']:.0f}/100 and audit {c['audit_score']:.0f}/100 ({c['audit_status']}).",
    ]
    if c.get("is_pinned"):
        parts.insert(0, "Pinned by manager.")
    return " ".join(parts)
