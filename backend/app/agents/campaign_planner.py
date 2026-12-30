"""Central Multi-Agent AI Campaign Planner & Orchestrator.

Coordinates:
1. Natural-language brief extraction
2. Agent 1: Trend Scout
3. Agent 2: Influencer Intel (trained scikit-learn models)
4. Agent 3: Campaign Auditor (Isolation Forest + statistical rules)
5. Conflict detection & resolution (e.g. high predicted views vs. audit risk)
6. Constrained Budget Optimization & Most-Followed Baseline comparison
7. True stateful natural-language campaign revisions
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Optional

import pandas as pd

from app.agents.campaign_auditor import campaign_auditor
from app.agents.influencer_intel import influencer_intel
from app.agents.trend_scout import trend_scout
from app.config import CREATORS_SUMMARY_PATH, PROCESSED_POSTS_PATH
from app.services.budget_optimizer import optimize_budget
from app.services.nl_parser import extract_campaign_brief, parse_chat_command


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class CampaignPlanner:
    def __init__(self) -> None:
        self._creators_df: Optional[pd.DataFrame] = None
        self._recent_posts_map: dict[str, list[dict[str, Any]]] = {}

    def _ensure_data(self) -> None:
        if self._creators_df is None:
            self._creators_df = pd.read_csv(CREATORS_SUMMARY_PATH)
        if not self._recent_posts_map and PROCESSED_POSTS_PATH.exists():
            posts = pd.read_csv(
                PROCESSED_POSTS_PATH,
                usecols=["creator_id", "post_date", "category", "views", "likes", "comment_count", "engagement_rate"],
            )
            posts = posts.sort_values("post_date")
            for cid, grp in posts.groupby("creator_id"):
                tail = grp.tail(6)
                self._recent_posts_map[str(cid)] = [
                    {
                        "post_date": str(r["post_date"]),
                        "category": str(r["category"]),
                        "views": int(r["views"]),
                        "likes": int(r["likes"]),
                        "comments": int(r["comment_count"]),
                        "engagement_rate": round(float(r["engagement_rate"]), 5),
                        "provenance": "observed",
                    }
                    for _, r in tail.iterrows()
                ]

    def get_creator_roster(self) -> pd.DataFrame:
        self._ensure_data()
        assert self._creators_df is not None
        return self._creators_df.copy()

    def get_creator_history(self, creator_id: str) -> list[dict[str, Any]]:
        self._ensure_data()
        return self._recent_posts_map.get(creator_id, [])

    def build_plan(
        self,
        raw_prompt: str,
        budget_inr: Optional[int] = None,
        strategy: str = "balanced",
        included_creators: list[str] | None = None,
        excluded_creators: list[str] | None = None,
        existing_id: Optional[str] = None,
        existing_created_at: Optional[str] = None,
        existing_chat: list[dict[str, Any]] | None = None,
        brief_override: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        self._ensure_data()
        assert self._creators_df is not None

        brief = brief_override or extract_campaign_brief(raw_prompt, budget_override=budget_inr)
        if budget_inr is not None:
            brief["budget_inr"] = int(budget_inr)
        target_budget = int(brief["budget_inr"])

        search_context = " ".join([
            brief["raw_prompt"],
            brief["product"],
            brief["audience"],
            " ".join(brief.get("objectives", [])),
        ])

        # Execute all three specialized agents
        trend_report = trend_scout.analyze(search_context, top_k=8)
        intel_report = influencer_intel.evaluate_all()
        audit_report = campaign_auditor.audit_all(
            trend_report["relevance_by_category"], search_context
        )

        # Merge all three agents & explicitly detect conflicts
        candidates: list[dict[str, Any]] = []
        conflicts: list[dict[str, Any]] = []

        all_pred_views = [
            p["predicted_views"]["expected"] for p in intel_report["predictions"].values()
        ]
        high_views_threshold = float(pd.Series(all_pred_views).quantile(0.70)) if all_pred_views else 0.0

        for _, row in self._creators_df.iterrows():
            cid = str(row["creator_id"])
            cat = str(row["category"])
            pred = intel_report["predictions"][cid]
            audit = audit_report["audits"][cid]
            trend_rel = trend_report["relevance_by_category"].get(cat, 0.55) * 100.0
            sim_price = int(row["simulated_price_inr"])
            exp_views = float(pred["predicted_views"]["expected"])
            cpm = (sim_price / (exp_views / 1000.0)) if exp_views > 0 else 0.0

            conflict_note: Optional[str] = None
            # Conflict 1: High ML predicted views vs. Auditor risk flag
            if exp_views >= high_views_threshold and audit["status"] == "Flagged":
                conflict_note = (
                    f"Conflict detected: Influencer Intel predicts strong reach ({exp_views:,.0f} views), "
                    f"but Campaign Auditor flagged unusual patterns ({audit['audit_score']:.0f}/100). "
                    "Priority penalized and excluded from auto-allocation pending review."
                )
                conflicts.append({
                    "creator_id": cid,
                    "issue": (
                        f"Strong predicted views ({exp_views:,.0f}) vs. Flagged audit status ({audit['audit_score']:.0f}/100)."
                    ),
                    "resolution": "Penalized composite score (-32 pts) and blocked automatic spend allocation.",
                    "agents_involved": ["Influencer Intel", "Campaign Auditor"],
                })
            # Conflict 2: Strong views vs. Needs Review
            elif exp_views >= high_views_threshold and audit["status"] == "Needs Review":
                conflict_note = (
                    f"Caution: Strong predicted views ({exp_views:,.0f}), but Campaign Auditor marked "
                    f"'{audit['status']}' ({audit['audit_score']:.0f}/100). Rank modestly penalized (-12 pts)."
                )
                conflicts.append({
                    "creator_id": cid,
                    "issue": (
                        f"High reach creator ({exp_views:,.0f} views) triggered review indicator(s)."
                    ),
                    "resolution": "Reduced ranking priority (-12 pts); retain only if ROI justifies review.",
                    "agents_involved": ["Influencer Intel", "Campaign Auditor"],
                })
            # Conflict 3: High category trend relevance vs. negative momentum lift
            elif trend_rel >= 78.0 and pred["lift_vs_history_pct"] <= -22.0:
                conflict_note = (
                    f"Conflict: {cat} trend relevance is high ({trend_rel:.0f}/100), "
                    f"but creator's recent forecast sits {pred['lift_vs_history_pct']:.1f}% below historical average."
                )
                conflicts.append({
                    "creator_id": cid,
                    "issue": f"High trend fit ({cat}) vs. softening creator momentum ({pred['lift_vs_history_pct']:+.1f}%).",
                    "resolution": "Balanced score weighs both trend tailwind and creator-specific forecast.",
                    "agents_involved": ["Trend Scout", "Influencer Intel"],
                })

            candidates.append({
                "creator_id": cid,
                "display_label": str(row["display_label"]),
                "category": cat,
                "post_count": int(row["post_count"]),
                "historical_avg_views": round(float(row["avg_views"]), 0),
                "historical_median_views": round(float(row["median_views"]), 0),
                "historical_avg_engagement_rate": round(float(row["avg_engagement_rate"]), 5),
                "avg_likes": round(float(row["avg_likes"]), 0),
                "avg_comments": round(float(row["avg_comments"]), 0),
                "follower_proxy": int(row["follower_proxy"]),
                "simulated_price_inr": sim_price,
                "price_provenance": "simulated",
                "predicted_views": pred["predicted_views"],
                "predicted_engagements": pred["predicted_engagements"],
                "predicted_engagement_rate": pred["predicted_engagement_rate"],
                "lift_vs_history_pct": pred["lift_vs_history_pct"],
                "confidence_level": pred["confidence_level"],
                "confidence_score": pred["confidence_score"],
                "trend_relevance_score": round(trend_rel, 1),
                "brand_relevance_score": audit["brand_relevance_score"],
                "audit_score": audit["audit_score"],
                "audit_status": audit["status"],
                "audit_evidence": audit["evidence"],
                "conflict_note": conflict_note,
                "cost_per_thousand_predicted_views": round(cpm, 1),
                "recent_posts": self._recent_posts_map.get(cid, []),
            })

        opt = optimize_budget(
            candidates=candidates,
            budget_inr=target_budget,
            strategy=strategy,
            included_creators=included_creators,
            excluded_creators=excluded_creators,
        )

        m = opt["metrics"]
        bc = opt["baseline_comparison"]
        top_trend = trend_report["topics"][0]["category"] if trend_report["topics"] else "N/A"
        exec_expl = (
            f"For {brief['product']} targeting {brief['audience']} on a ₹{target_budget:,} budget "
            f"({strategy.replace('_', ' ')} strategy), Spend It Right AI allocated "
            f"₹{m['allocated_budget_inr']:,} ({m['utilization_pct']:.1f}%) across "
            f"{m['recommended_creator_count']} creators, leaving ₹{m['remaining_budget_inr']:,} unspent. "
            f"Top trend affinity is {top_trend}. Expected reach is "
            f"{m['predicted_views_expected']:,.0f} views (80% interval: "
            f"{m['predicted_views_low']:,.0f}–{m['predicted_views_high']:,.0f}) and "
            f"{m['predicted_engagements']:,.0f} engagements ({m['blended_engagement_rate']*100:.2f}% ER). "
            f"{m['flagged_excluded_count']} flagged creator(s) were automatically withheld from spend. "
            f"Compared with the most-followed baseline under the same budget, this plan achieves "
            f"{bc['views_delta_pct']:+.1f}% predicted views and {bc['audit_delta_points']:+.1f} audit points."
        )

        now = _now_iso()
        agent_statuses = [
            {
                "agent_id": trend_report["agent_id"],
                "agent_name": trend_report["agent_name"],
                "status": trend_report["status"],
                "headline": trend_report["headline"],
                "details": trend_report["details"],
                "key_metrics": trend_report["key_metrics"],
                "provenance": trend_report["provenance"],
            },
            {
                "agent_id": intel_report["agent_id"],
                "agent_name": intel_report["agent_name"],
                "status": intel_report["status"],
                "headline": intel_report["headline"],
                "details": intel_report["details"],
                "key_metrics": intel_report["key_metrics"],
                "provenance": intel_report["provenance"],
            },
            {
                "agent_id": audit_report["agent_id"],
                "agent_name": audit_report["agent_name"],
                "status": audit_report["status"],
                "headline": audit_report["headline"],
                "details": audit_report["details"],
                "key_metrics": audit_report["key_metrics"],
                "provenance": audit_report["provenance"],
            },
        ]

        chat = list(existing_chat or [])
        if not chat:
            chat.append({
                "role": "assistant",
                "text": exec_expl,
                "timestamp": now,
                "actions_taken": [
                    "Extracted campaign brief",
                    "Executed Trend Scout, Influencer Intel, Campaign Auditor",
                    f"Resolved {len(conflicts)} agent disagreement(s)",
                    f"Optimized ₹{target_budget:,} budget across {m['recommended_creator_count']} creators",
                ],
                "diff_summary": None,
            })

        return {
            "id": existing_id or f"camp_{uuid.uuid4().hex[:8]}",
            "created_at": existing_created_at or now,
            "updated_at": now,
            "status": "draft",
            "approved_at": None,
            "approved_by": None,
            "approval_notes": None,
            "strategy": strategy,
            "brief": brief,
            "metrics": m,
            "agent_statuses": agent_statuses,
            "trend_topics": trend_report["topics"],
            "conflicts": conflicts[:10],
            "recommendations": opt["selected"],
            "rejected_creators": opt["rejected"][:25],
            "rejection_lookup": {
                c["creator_id"]: {
                    "creator_id": c["creator_id"],
                    "category": c["category"],
                    "combined_score": c["combined_score"],
                    "audit_status": c["audit_status"],
                    "audit_score": c["audit_score"],
                    "simulated_price_inr": c["simulated_price_inr"],
                    "exclusion_reason": c.get("exclusion_reason") or c.get("selection_reason"),
                    "audit_evidence": c.get("audit_evidence", []),
                }
                for c in opt["rejected"]
            },
            "baseline_comparison": bc,
            "included_creators": list(included_creators or []),
            "excluded_creators": list(excluded_creators or []),
            "executive_explanation": exec_expl,
            "chat_history": chat,
        }

    def apply_chat_command(self, campaign: dict[str, Any], message: str) -> dict[str, Any]:
        """Interpret a natural-language request (single or compound), mutate state, recalculate, and explain."""
        parsed = parse_chat_command(message)
        intent = parsed["intent"]
        old_metrics = campaign["metrics"]
        old_budget = old_metrics["total_budget_inr"]
        old_strategy = campaign["strategy"]

        included = list(campaign.get("included_creators", []))
        excluded = list(campaign.get("excluded_creators", []))
        new_budget = old_budget
        new_strategy = old_strategy
        actions: list[str] = []
        reply_text = ""
        recalc = False

        all_creators_by_id = {
            c["creator_id"]: c
            for c in campaign["recommendations"] + campaign["rejected_creators"]
        }
        rej_lookup = campaign.get("rejection_lookup", {})

        if intent == "explain_selection":
            target = parsed["target_creators"][0] if parsed["target_creators"] else None
            c = all_creators_by_id.get(target) if target else (
                campaign["recommendations"][0] if campaign["recommendations"] else None
            )
            if c:
                reply_text = (
                    f"**Why {c['creator_id']} ({c['category']}) is {'selected' if c['selected'] else 'not selected'}:**\n"
                    f"- **Combined Score:** {c['combined_score']}/100\n"
                    f"- **Predicted Performance:** {c['predicted_views']['expected']:,.0f} views "
                    f"({c['predicted_views']['low']:,.0f}–{c['predicted_views']['high']:,.0f} 80% interval), "
                    f"{c['predicted_engagement_rate']*100:.2f}% ER ({c['lift_vs_history_pct']:+.1f}% vs history)\n"
                    f"- **Simulated Price:** ₹{c['simulated_price_inr']:,} (CPM ₹{c['cost_per_thousand_predicted_views']:,.0f})\n"
                    f"- **Audit Status:** {c['audit_status']} ({c['audit_score']}/100)\n"
                    f"- **Reasoning:** {c['selection_reason']}"
                )
                if c.get("conflict_note"):
                    reply_text += f"\n- **Agent Conflict Note:** {c['conflict_note']}"
            elif target and target in rej_lookup:
                rinfo = rej_lookup[target]
                reply_text = (
                    f"**{target} ({rinfo['category']}) was not selected:**\n"
                    f"- **Combined Score:** {rinfo['combined_score']}/100\n"
                    f"- **Audit Status:** {rinfo['audit_status']} ({rinfo['audit_score']}/100)\n"
                    f"- **Simulated Price:** ₹{rinfo['simulated_price_inr']:,}\n"
                    f"- **Reason:** {rinfo['exclusion_reason']}"
                )
            else:
                reply_text = "I couldn't find that creator ID in this campaign. Try mentioning one like `Creator_052`."

        elif intent == "explain_rejection":
            target = parsed["target_creators"][0] if parsed["target_creators"] else None
            c = all_creators_by_id.get(target) if target else None
            rinfo = rej_lookup.get(target) if target else None
            if not c and not rinfo:
                flagged = [x for x in campaign["rejected_creators"] if x["audit_status"] == "Flagged"]
                c = flagged[0] if flagged else (campaign["rejected_creators"][0] if campaign["rejected_creators"] else None)
            if c:
                ev_lines = "; ".join(f"{e['flag']} ({e['metric_value']})" for e in c["audit_evidence"])
                reply_text = (
                    f"**Why {c['creator_id']} ({c['category']}) was excluded:**\n"
                    f"- {c.get('exclusion_reason') or c['selection_reason']}\n"
                    f"- **Audit Evidence:** {ev_lines}\n"
                    f"- *Note: Automated flags indicate patterns requiring review, not proof of fraud.*"
                )
            elif rinfo:
                ev_lines = "; ".join(f"{e['flag']} ({e['metric_value']})" for e in rinfo.get("audit_evidence", []))
                reply_text = (
                    f"**Why {rinfo['creator_id']} ({rinfo['category']}) was excluded:**\n"
                    f"- {rinfo['exclusion_reason']}\n"
                    f"- **Audit Evidence:** {ev_lines or 'No unusual anomaly flags'}\n"
                    f"- *Note: Automated flags indicate patterns requiring review, not proof of fraud.*"
                )
            else:
                reply_text = "No excluded creators are currently available to explain."

        elif intent == "compare_plans":
            alt_budget = parsed["compare_budget"] or (
                600_000 if old_budget >= 900_000 else 1_000_000
            )
            alt_strategy = "affordable" if alt_budget < old_budget else "balanced"
            alt = self.build_plan(
                raw_prompt=campaign["brief"]["raw_prompt"],
                budget_inr=alt_budget,
                strategy=alt_strategy,
                included_creators=included,
                excluded_creators=excluded,
                brief_override=dict(campaign["brief"]),
            )
            am = alt["metrics"]
            reply_text = (
                f"**Comparison: Current Plan (₹{old_budget:,}, {old_strategy}) vs. Alternative (₹{alt_budget:,}, {alt_strategy})**\n"
                f"- **Allocated:** ₹{old_metrics['allocated_budget_inr']:,} vs ₹{am['allocated_budget_inr']:,}\n"
                f"- **Creators:** {old_metrics['recommended_creator_count']} vs {am['recommended_creator_count']}\n"
                f"- **Predicted Views:** {old_metrics['predicted_views_expected']:,.0f} vs {am['predicted_views_expected']:,.0f}\n"
                f"- **Predicted Engagements:** {old_metrics['predicted_engagements']:,.0f} vs {am['predicted_engagements']:,.0f}\n"
                f"- **Avg Audit Score:** {old_metrics['avg_audit_score']:.1f} vs {am['avg_audit_score']:.1f}\n"
                "Open the **Compare Plans** tab to inspect full creator-by-creator differences!"
            )
            actions.append(f"Compared ₹{old_budget:,} plan with ₹{alt_budget:,} ({alt_strategy}) plan")

        elif parsed.get("is_mutation"):
            if parsed["budget_inr"] is not None:
                new_budget = int(parsed["budget_inr"])
                actions.append(f"Updated budget: ₹{old_budget:,} → ₹{new_budget:,}")
                recalc = True

            if parsed["strategy"] is not None:
                new_strategy = parsed["strategy"]
                actions.append(f"Strategy: {old_strategy} → {new_strategy}")
                recalc = True

            targets_exclude = list(parsed["exclude_creators"])
            if parsed.get("implicit_exclude_last") and not targets_exclude and campaign["recommendations"]:
                targets_exclude.append(campaign["recommendations"][-1]["creator_id"])
            for tid in targets_exclude:
                if tid not in excluded:
                    excluded.append(tid)
                if tid in included:
                    included.remove(tid)
                actions.append(f"Excluded {tid}")
                recalc = True

            for tid in parsed["include_creators"]:
                if tid not in included:
                    included.append(tid)
                if tid in excluded:
                    excluded.remove(tid)
                actions.append(f"Pinned {tid}")
                recalc = True

        else:
            reply_text = (
                "I updated nothing because I didn't detect a concrete campaign change. "
                "Try commands like:\n"
                "- *\"Reduce my budget to 6 lakhs\"*\n"
                "- *\"Reduce budget to 6 lakhs and remove Creator_052\"*\n"
                "- *\"Find creators with better engagement\"*\n"
                "- *\"Show me a more affordable campaign\"*\n"
                "- *\"Why did you select Creator_052?\"*\n"
                "- *\"Why did you reject this creator?\"*\n"
                "- *\"Compare with a 6 lakh plan\"*"
            )

        now = _now_iso()
        chat = list(campaign.get("chat_history", []))
        chat.append({
            "role": "user",
            "text": message,
            "timestamp": now,
            "actions_taken": [],
            "diff_summary": None,
        })

        diff_summary = None
        if recalc:
            updated = self.build_plan(
                raw_prompt=campaign["brief"]["raw_prompt"],
                budget_inr=new_budget,
                strategy=new_strategy,
                included_creators=included,
                excluded_creators=excluded,
                existing_id=campaign["id"],
                existing_created_at=campaign["created_at"],
                existing_chat=chat,
                brief_override=dict(campaign["brief"]),
            )
            nm = updated["metrics"]
            v_diff = nm["predicted_views_expected"] - old_metrics["predicted_views_expected"]
            e_diff = nm["predicted_engagements"] - old_metrics["predicted_engagements"]
            b_diff = nm["allocated_budget_inr"] - old_metrics["allocated_budget_inr"]
            diff_summary = {
                "budget_delta_inr": int(b_diff),
                "views_delta": round(v_diff, 0),
                "engagements_delta": round(e_diff, 0),
                "creator_count_before": old_metrics["recommended_creator_count"],
                "creator_count_after": nm["recommended_creator_count"],
            }
            reply_text = (
                f"Done! I updated the campaign and re-ran budget optimization.\n"
                f"- **Budget:** ₹{old_budget:,} → ₹{new_budget:,} (allocated ₹{nm['allocated_budget_inr']:,}, remaining ₹{nm['remaining_budget_inr']:,})\n"
                f"- **Strategy:** {old_strategy.replace('_', ' ')} → {new_strategy.replace('_', ' ')}\n"
                f"- **Creators:** {old_metrics['recommended_creator_count']} → {nm['recommended_creator_count']}\n"
                f"- **Predicted Views:** {old_metrics['predicted_views_expected']:,.0f} → {nm['predicted_views_expected']:,.0f} ({v_diff:+,.0f})\n"
                f"- **Predicted Engagements:** {old_metrics['predicted_engagements']:,.0f} → {nm['predicted_engagements']:,.0f} ({e_diff:+,.0f})"
            )
            updated["chat_history"].append({
                "role": "assistant",
                "text": reply_text,
                "timestamp": _now_iso(),
                "actions_taken": actions,
                "diff_summary": diff_summary,
            })
            return updated

        chat.append({
            "role": "assistant",
            "text": reply_text,
            "timestamp": _now_iso(),
            "actions_taken": actions,
            "diff_summary": diff_summary,
        })
        campaign = dict(campaign)
        campaign["chat_history"] = chat
        campaign["updated_at"] = _now_iso()
        return campaign


planner = CampaignPlanner()
