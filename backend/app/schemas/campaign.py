"""Pydantic schemas for campaigns, agent reports, and NL updates."""

from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field

from app.schemas.influencer import CreatorRecommendation

StrategyType = Literal[
    "balanced",
    "max_reach",
    "max_engagement",
    "low_risk",
    "affordable",
]


class CampaignGoalInput(BaseModel):
    raw_prompt: str = Field(
        default="We are launching a sunscreen brand for college students with a budget of 10 lakhs.",
        min_length=3,
    )
    budget_inr: Optional[int] = Field(default=None, ge=50_000, le=50_000_000)
    strategy: StrategyType = "balanced"
    included_creators: list[str] = Field(default_factory=list)
    excluded_creators: list[str] = Field(default_factory=list)


class CampaignUpdateRequest(BaseModel):
    budget_inr: Optional[int] = Field(default=None, ge=50_000, le=50_000_000)
    strategy: Optional[StrategyType] = None
    product: Optional[str] = None
    audience: Optional[str] = None
    objectives: Optional[list[str]] = None
    add_include_creator: Optional[str] = None
    remove_include_creator: Optional[str] = None
    add_exclude_creator: Optional[str] = None
    remove_exclude_creator: Optional[str] = None
    included_creators: Optional[list[str]] = None
    excluded_creators: Optional[list[str]] = None


class ChatCommandRequest(BaseModel):
    message: str = Field(..., min_length=2)


class CompareRequest(BaseModel):
    budget_a: Optional[int] = Field(default=None, ge=50_000, le=50_000_000)
    strategy_a: Optional[StrategyType] = None
    budget_b: int = Field(..., ge=50_000, le=50_000_000)
    strategy_b: StrategyType = "balanced"


class ApprovalRequest(BaseModel):
    approved_by: str = Field(default="Brand Manager")
    notes: str = Field(default="")
    acknowledged_disclaimers: bool = Field(default=True)


class TrendTopic(BaseModel):
    category: str
    trend_status: Literal["Growing", "Stable", "Declining"]
    historical_post_count: int
    total_observed_views: int
    growth_rate_pct: float
    forecast_next_period_growth_pct: float
    forecast_monthly_views_avg: float
    campaign_relevance: Literal["High", "Medium", "Low"]
    relevance_score: float
    top_keywords: list[str] = Field(default_factory=list)
    explanation: str
    series: list[dict[str, str | int | float]] = Field(default_factory=list)
    provenance: str = "observed+forecast"


class AgentStatusSummary(BaseModel):
    agent_id: Literal["trend_scout", "influencer_intel", "campaign_auditor"]
    agent_name: str
    status: Literal["completed", "warning"]
    headline: str
    details: str
    key_metrics: dict[str, str | int | float] = Field(default_factory=dict)
    provenance: str


class AgentConflict(BaseModel):
    creator_id: str
    issue: str
    resolution: str
    agents_involved: list[str]


class BaselineComparison(BaseModel):
    baseline_name: str = "Most-Followed-Creators Baseline (Simulated Audience Proxy)"
    baseline_budget_used_inr: int
    baseline_predicted_views: float
    baseline_predicted_engagements: float
    baseline_avg_audit_score: float
    baseline_creators: list[str]
    ai_budget_used_inr: int
    ai_predicted_views: float
    ai_predicted_engagements: float
    ai_avg_audit_score: float
    views_delta_pct: float
    engagements_delta_pct: float
    audit_delta_points: float
    summary: str
    note: str = (
        "Both plans use the exact same budget cap and simulated creator prices. "
        "Because the public dataset lacks raw subscriber counts, follower scale is "
        "proxied monotonically from historical median reach."
    )


class CampaignSummaryMetrics(BaseModel):
    total_budget_inr: int
    allocated_budget_inr: int
    remaining_budget_inr: int
    utilization_pct: float
    predicted_views_low: float
    predicted_views_expected: float
    predicted_views_high: float
    predicted_engagements: float
    blended_engagement_rate: float
    recommended_creator_count: int
    audit_warning_count: int
    flagged_excluded_count: int
    avg_audit_score: float
    avg_confidence_score: float
    confidence_label: Literal["High", "Medium", "Low"]
    blended_cpm_inr: float


class ExtractedBrief(BaseModel):
    raw_prompt: str
    product: str
    audience: str
    objectives: list[str]
    budget_inr: int
    category_keywords: list[str]
    parser_mode: str


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    text: str
    timestamp: str
    actions_taken: list[str] = Field(default_factory=list)
    diff_summary: Optional[dict[str, str | int | float]] = None


class CampaignPlan(BaseModel):
    id: str
    created_at: str
    updated_at: str
    status: Literal["draft", "approved"] = "draft"
    approved_at: Optional[str] = None
    approved_by: Optional[str] = None
    approval_notes: Optional[str] = None
    strategy: StrategyType = "balanced"
    brief: ExtractedBrief
    metrics: CampaignSummaryMetrics
    agent_statuses: list[AgentStatusSummary]
    trend_topics: list[TrendTopic]
    conflicts: list[AgentConflict]
    recommendations: list[CreatorRecommendation]
    rejected_creators: list[CreatorRecommendation]
    baseline_comparison: BaselineComparison
    included_creators: list[str] = Field(default_factory=list)
    excluded_creators: list[str] = Field(default_factory=list)
    executive_explanation: str
    chat_history: list[ChatMessage] = Field(default_factory=list)
    provenance_legend: dict[str, str] = Field(
        default_factory=lambda: {
            "observed": "Actual values from the public historical creator-post dataset (anonymized).",
            "predicted": "Generated by the trained scikit-learn regression pipeline (chronological test).",
            "simulated": "Simulated collaboration pricing & audience proxy used for budget planning.",
            "estimated": "Computed aggregate metrics, trend forecasts, and statistical audit scores.",
        }
    )


class AgentRunRequest(BaseModel):
    raw_prompt: str = "We are launching a sunscreen brand for college students with a budget of 10 lakhs."
    budget_inr: int = 1_000_000
    strategy: StrategyType = "balanced"
    agent: Literal["all", "trend_scout", "influencer_intel", "campaign_auditor"] = "all"
