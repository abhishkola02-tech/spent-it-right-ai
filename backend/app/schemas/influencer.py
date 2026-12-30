"""Pydantic schemas for creators, posts, and ML predictions."""

from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field

DataProvenance = Literal["observed", "predicted", "simulated", "estimated"]


class PredictionRange(BaseModel):
    low: float = Field(..., description="10th percentile predicted views")
    expected: float = Field(..., description="Expected (median/point) predicted views")
    high: float = Field(..., description="90th percentile predicted views")
    interval_label: str = Field(default="80% prediction interval")


class PredictionRequest(BaseModel):
    creator_id: str
    category: Optional[str] = None
    title_length: Optional[int] = None
    tag_count: Optional[int] = None


class PredictionResponse(BaseModel):
    creator_id: str
    category: str
    predicted_views: PredictionRange
    predicted_engagement_rate: float
    predicted_engagements: float
    historical_avg_views: float
    lift_vs_history_pct: float
    confidence_level: Literal["High", "Medium", "Low"]
    confidence_score: float
    model_name: str
    explanation: str
    top_factors: list[dict[str, str | float]] = Field(default_factory=list)
    provenance: DataProvenance = "predicted"


class AuditEvidence(BaseModel):
    flag: str
    severity: Literal["info", "warning", "high"]
    metric_value: str
    detail: str


class AuditResult(BaseModel):
    creator_id: str
    audit_score: float = Field(..., ge=0, le=100)
    status: Literal["Low Risk", "Needs Review", "Flagged"]
    anomaly_score: float
    brand_relevance_score: float
    consistency_score: float
    brand_safety_flags: list[str] = Field(default_factory=list)
    evidence: list[AuditEvidence] = Field(default_factory=list)
    summary: str
    disclaimer: str = (
        "Automated indicators flag unusual patterns for human review only; "
        "they are not proof of fraud or misconduct."
    )
    provenance: DataProvenance = "estimated"


class CreatorHistoricalPost(BaseModel):
    post_date: str
    category: str
    views: int
    likes: int
    comments: int
    engagement_rate: float
    provenance: DataProvenance = "observed"


class CreatorRecommendation(BaseModel):
    creator_id: str
    display_label: str
    category: str
    post_count: int
    historical_avg_views: float
    historical_median_views: float
    historical_avg_engagement_rate: float
    avg_likes: float
    avg_comments: float
    follower_proxy: int = Field(
        ...,
        description="Simulated/estimated audience scale derived from historical view reach (source dataset lacks raw subscriber count).",
    )
    simulated_price_inr: int
    price_provenance: DataProvenance = "simulated"
    predicted_views: PredictionRange
    predicted_engagements: float
    predicted_engagement_rate: float
    lift_vs_history_pct: float
    confidence_level: Literal["High", "Medium", "Low"]
    confidence_score: float
    trend_relevance_score: float
    brand_relevance_score: float
    audit_score: float
    audit_status: Literal["Low Risk", "Needs Review", "Flagged"]
    audit_evidence: list[AuditEvidence] = Field(default_factory=list)
    combined_score: float
    selected: bool
    allocated_budget_inr: int
    selection_reason: str
    conflict_note: Optional[str] = None
    exclusion_reason: Optional[str] = None
    is_pinned: bool = False
    is_excluded_by_user: bool = False
    cost_per_thousand_predicted_views: float
    recent_posts: list[CreatorHistoricalPost] = Field(default_factory=list)
