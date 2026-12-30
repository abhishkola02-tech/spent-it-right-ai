"""Agent 3: Campaign Auditor.

Evaluates creator reliability and brand suitability using:
1. Trained Isolation Forest anomaly detector on engagement/view ratios (vectorized).
2. Statistical z-score checks against peer distributions.
3. Historical view volatility (consistency).
4. Disabled comments/ratings and content brand-safety keyword indicators.

IMPORTANT: Flags indicate unusual patterns requiring human review —
never proof of fraud or misconduct.
"""

from __future__ import annotations

from typing import Any, Optional

import joblib
import numpy as np
import pandas as pd

from app.config import AUDITOR_ARTIFACT_PATH, CREATORS_SUMMARY_PATH


class CampaignAuditorAgent:
    """Statistical anomaly & brand-safety auditing agent."""

    def __init__(self) -> None:
        self._bundle: Optional[dict[str, Any]] = None
        self._creators_df: Optional[pd.DataFrame] = None
        self._iso_cache: dict[str, tuple[float, bool]] = {}

    def _ensure_loaded(self) -> None:
        if self._bundle is None:
            if not AUDITOR_ARTIFACT_PATH.exists():
                raise FileNotFoundError(
                    f"Auditor model missing at {AUDITOR_ARTIFACT_PATH}. "
                    "Run `python -m app.ml.train_model` first."
                )
            self._bundle = joblib.load(AUDITOR_ARTIFACT_PATH)
        if self._creators_df is None:
            df = pd.read_csv(CREATORS_SUMMARY_PATH).set_index("creator_id", drop=False)
            self._creators_df = df
            # Vectorized one-shot Isolation Forest scoring for all creators (~5ms total)
            feat_cols = self._bundle["feature_cols"]
            X = df[feat_cols].fillna(0.0).values
            X_scaled = self._bundle["scaler"].transform(X)
            iso = self._bundle["isolation_forest"]
            scores = iso.decision_function(X_scaled)
            preds = iso.predict(X_scaled)
            self._iso_cache = {
                str(cid): (float(scores[i]), int(preds[i]) == -1)
                for i, cid in enumerate(df.index)
            }

    def _build_audit(
        self,
        creator_id: str,
        row: pd.Series,
        raw_df: float,
        is_iso_outlier: bool,
        category_relevance_score: float = 65.0,
        brief_text: str = "",
    ) -> dict[str, Any]:
        assert self._bundle is not None
        anomaly_risk = float(np.clip((0.18 - raw_df) / 0.36 * 100.0, 0.0, 100.0))

        evidence: list[dict[str, str]] = []
        penalties = 0.0

        # 1. Isolation Forest overall pattern
        if is_iso_outlier:
            penalties += 22.0
            evidence.append({
                "flag": "Multivariate statistical outlier",
                "severity": "warning",
                "metric_value": f"IF score {raw_df:+.3f}",
                "detail": (
                    "Combined engagement, volatility, and interaction ratios sit outside "
                    "the typical cluster of observed peers (indicator for review)."
                ),
            })

        # 2. Extreme engagement rate z-score check
        means = self._bundle["feature_means"]
        stds = self._bundle["feature_stds"]
        eng = float(row["avg_engagement_rate"])
        eng_z = (eng - means["avg_engagement_rate"]) / stds["avg_engagement_rate"]
        if eng_z > 2.4:
            penalties += 12.0
            evidence.append({
                "flag": "Unusually high engagement rate",
                "severity": "warning",
                "metric_value": f"{eng * 100:.2f}% (z={eng_z:+.1f})",
                "detail": (
                    "Engagement rate is substantially above peer average; verify audience "
                    "authenticity and recent viral spikes before contracting."
                ),
            })
        elif eng_z < -1.5:
            penalties += 8.0
            evidence.append({
                "flag": "Below-typical engagement rate",
                "severity": "info",
                "metric_value": f"{eng * 100:.2f}% (z={eng_z:+.1f})",
                "detail": "Views generate relatively few likes/comments compared with peers.",
            })

        # 3. View consistency (Coefficient of Variation)
        cv = float(row["cv_views"])
        consistency_score = float(np.clip((1.15 - cv * 0.6) * 100.0, 18.0, 98.0))
        if cv > 1.35:
            penalties += 15.0
            evidence.append({
                "flag": "High view volatility",
                "severity": "warning",
                "metric_value": f"CV = {cv:.2f}",
                "detail": (
                    "Historical post performance swings sharply between viral spikes and "
                    "low-reach posts, increasing campaign outcome uncertainty."
                ),
            })

        # 4. Disabled comments / ratings
        c_dis = float(row.get("comments_disabled_ratio", 0.0) or 0.0)
        r_dis = float(row.get("ratings_disabled_ratio", 0.0) or 0.0)
        if c_dis > 0.25 or r_dis > 0.25:
            penalties += 20.0
            evidence.append({
                "flag": "Restricted audience interaction",
                "severity": "high",
                "metric_value": f"Comments off {c_dis*100:.0f}%, Ratings off {r_dis*100:.0f}%",
                "detail": (
                    "A notable share of historical posts disabled comments or ratings, "
                    "limiting transparency and engagement verification."
                ),
            })

        # 5. Unusually high dislike ratio
        d_ratio = float(row.get("avg_dislike_ratio", 0.0) or 0.0)
        if d_ratio > 0.008:
            penalties += 10.0
            evidence.append({
                "flag": "Elevated negative reaction ratio",
                "severity": "warning",
                "metric_value": f"{d_ratio * 100:.2f}% dislike/view",
                "detail": (
                    "Dislike-to-view ratio is elevated relative to peers, which can signal "
                    "polarizing content or sentiment risk."
                ),
            })

        # 6. Content brand-safety keywords in historical metadata
        risk_count = int(row.get("risk_post_count", 0) or 0)
        risk_kws = [
            k.strip() for k in str(row.get("risk_keywords_str", "")).split(",") if k.strip()
        ]
        brand_safety_flags: list[str] = []
        if risk_count > 0 and risk_kws:
            post_pct = risk_count / max(int(row["post_count"]), 1) * 100.0
            if post_pct >= 12.0 or risk_count >= 3:
                penalties += min(24.0, 8.0 + risk_count * 3.0)
                sev = "high" if risk_count >= 4 else "warning"
                brand_safety_flags = risk_kws[:5]
                evidence.append({
                    "flag": "Brand-safety keyword indicator",
                    "severity": sev,
                    "metric_value": f"{risk_count} post(s) ({post_pct:.0f}%)",
                    "detail": (
                        f"Metadata matched review terms ({', '.join(brand_safety_flags)}). "
                        "Inspect content tone manually for brand fit."
                    ),
                })

        # 7. Brand relevance boost/check from topic tokens + category relevance
        tokens_str = str(row.get("top_tokens_str", "") or "").lower()
        low_brief = brief_text.lower()
        bonus = 0.0
        for kw in ["skin", "beauty", "style", "fashion", "college", "summer", "travel", "fitness", "tech"]:
            if kw in low_brief and kw in tokens_str:
                bonus += 4.0
        brand_rel = float(np.clip(category_relevance_score + bonus, 20.0, 100.0))

        audit_score = float(np.clip(94.0 - penalties - (anomaly_risk * 0.14), 18.0, 96.0))
        if audit_score >= 70.0 and not any(e["severity"] == "high" for e in evidence):
            status = "Low Risk"
        elif audit_score >= 52.0:
            status = "Needs Review"
        else:
            status = "Flagged"

        if not evidence:
            evidence.append({
                "flag": "Consistent historical metrics",
                "severity": "info",
                "metric_value": f"CV={cv:.2f}, Eng={eng*100:.2f}%",
                "detail": "Engagement ratios, view consistency, and metadata show no unusual flags.",
            })

        summary = (
            f"Audit score {audit_score:.0f}/100 ({status}). "
            f"Consistency {consistency_score:.0f}/100, brand relevance {brand_rel:.0f}/100, "
            f"{len([e for e in evidence if e['severity'] != 'info'])} review flag(s)."
        )

        return {
            "creator_id": creator_id,
            "audit_score": round(audit_score, 1),
            "status": status,
            "anomaly_score": round(anomaly_risk, 1),
            "brand_relevance_score": round(brand_rel, 1),
            "consistency_score": round(consistency_score, 1),
            "brand_safety_flags": brand_safety_flags,
            "evidence": evidence,
            "summary": summary,
            "disclaimer": (
                "Automated indicators flag unusual patterns for human review only; "
                "they are not proof of fraud or misconduct."
            ),
            "provenance": "estimated",
        }

    def audit_creator(
        self,
        creator_id: str,
        category_relevance_score: float = 65.0,
        brief_text: str = "",
    ) -> dict[str, Any]:
        self._ensure_loaded()
        assert self._creators_df is not None
        row = self._creators_df.loc[creator_id]
        raw_df, is_out = self._iso_cache[creator_id]
        return self._build_audit(creator_id, row, raw_df, is_out, category_relevance_score, brief_text)

    def audit_all(
        self,
        relevance_by_category: dict[str, float],
        brief_text: str = "",
    ) -> dict[str, Any]:
        self._ensure_loaded()
        assert self._creators_df is not None

        results: dict[str, dict[str, Any]] = {}
        low_brief = brief_text.lower()
        for cid, row in self._creators_df.iterrows():
            cid_s = str(cid)
            cat = str(row["category"])
            rel_score = relevance_by_category.get(cat, 0.55) * 100.0
            raw_df, is_out = self._iso_cache[cid_s]
            results[cid_s] = self._build_audit(cid_s, row, raw_df, is_out, rel_score, low_brief)

        low_risk = sum(1 for r in results.values() if r["status"] == "Low Risk")
        needs_review = sum(1 for r in results.values() if r["status"] == "Needs Review")
        flagged = sum(1 for r in results.values() if r["status"] == "Flagged")

        return {
            "agent_id": "campaign_auditor",
            "agent_name": "Campaign Auditor",
            "status": "warning" if flagged > 0 else "completed",
            "headline": f"{low_risk} Low Risk · {needs_review} Needs Review · {flagged} Flagged",
            "details": (
                "Screened all anonymized creators using Isolation Forest multivariate outlier detection, "
                "engagement z-scores, historical consistency (CV), and brand-safety keyword checks. "
                "Flags indicate patterns requiring review, not proof of fraud."
            ),
            "key_metrics": {
                "low_risk": low_risk,
                "needs_review": needs_review,
                "flagged": flagged,
                "method": "Isolation Forest + z-scores + rules",
            },
            "audits": results,
            "provenance": "estimated",
        }


campaign_auditor = CampaignAuditorAgent()
