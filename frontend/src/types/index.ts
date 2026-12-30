export type DataProvenance = 'observed' | 'predicted' | 'simulated' | 'estimated' | 'observed+forecast'

export type StrategyType =
  | 'balanced'
  | 'max_reach'
  | 'max_engagement'
  | 'low_risk'
  | 'affordable'

export interface PredictionRange {
  low: number
  expected: number
  high: number
  interval_label: string
}

export interface AuditEvidence {
  flag: string
  severity: 'info' | 'warning' | 'high'
  metric_value: string
  detail: string
}

export interface HistoricalPost {
  post_date: string
  category: string
  views: number
  likes: number
  comments: number
  engagement_rate: number
  provenance: string
}

export interface CreatorRecommendation {
  creator_id: string
  display_label: string
  category: string
  post_count: number
  historical_avg_views: number
  historical_median_views: number
  historical_avg_engagement_rate: number
  avg_likes: number
  avg_comments: number
  follower_proxy: number
  simulated_price_inr: number
  price_provenance: DataProvenance
  predicted_views: PredictionRange
  predicted_engagements: number
  predicted_engagement_rate: number
  lift_vs_history_pct: number
  confidence_level: 'High' | 'Medium' | 'Low'
  confidence_score: number
  trend_relevance_score: number
  brand_relevance_score: number
  audit_score: number
  audit_status: 'Low Risk' | 'Needs Review' | 'Flagged'
  audit_evidence: AuditEvidence[]
  combined_score: number
  selected: boolean
  allocated_budget_inr: number
  selection_reason: string
  conflict_note?: string | null
  exclusion_reason?: string | null
  is_pinned: boolean
  is_excluded_by_user: boolean
  cost_per_thousand_predicted_views: number
  recent_posts: HistoricalPost[]
}

export interface TrendTopic {
  category: string
  trend_status: 'Growing' | 'Stable' | 'Declining'
  historical_post_count: number
  total_observed_views: number
  growth_rate_pct: number
  forecast_next_period_growth_pct: number
  forecast_monthly_views_avg: number
  campaign_relevance: 'High' | 'Medium' | 'Low'
  relevance_score: number
  top_keywords: string[]
  explanation: string
  series: {
    month: string
    post_count: number
    avg_views: number
    total_views: number
    is_forecast: boolean
  }[]
  provenance: string
}

export interface AgentStatusSummary {
  agent_id: 'trend_scout' | 'influencer_intel' | 'campaign_auditor'
  agent_name: string
  status: 'completed' | 'warning'
  headline: string
  details: string
  key_metrics: Record<string, string | number>
  provenance: string
}

export interface AgentConflict {
  creator_id: string
  issue: string
  resolution: string
  agents_involved: string[]
}

export interface BaselineComparison {
  baseline_name: string
  baseline_budget_used_inr: number
  baseline_predicted_views: number
  baseline_predicted_engagements: number
  baseline_avg_audit_score: number
  baseline_creators: string[]
  ai_budget_used_inr: number
  ai_predicted_views: number
  ai_predicted_engagements: number
  ai_avg_audit_score: number
  views_delta_pct: number
  engagements_delta_pct: number
  audit_delta_points: number
  summary: string
  note?: string
}

export interface CampaignSummaryMetrics {
  total_budget_inr: number
  allocated_budget_inr: number
  remaining_budget_inr: number
  utilization_pct: number
  predicted_views_low: number
  predicted_views_expected: number
  predicted_views_high: number
  predicted_engagements: number
  blended_engagement_rate: number
  recommended_creator_count: number
  audit_warning_count: number
  flagged_excluded_count: number
  avg_audit_score: number
  avg_confidence_score: number
  confidence_label: 'High' | 'Medium' | 'Low'
  blended_cpm_inr: number
}

export interface ChatMessage {
  role: 'user' | 'assistant'
  text: string
  timestamp: string
  actions_taken: string[]
  diff_summary?: Record<string, string | number> | null
}

export interface ExtractedBrief {
  raw_prompt: string
  product: string
  audience: string
  objectives: string[]
  budget_inr: number
  category_keywords: string[]
  parser_mode: string
}

export interface CampaignPlan {
  id: string
  created_at: string
  updated_at: string
  status: 'draft' | 'approved'
  approved_at?: string | null
  approved_by?: string | null
  approval_notes?: string | null
  strategy: StrategyType
  brief: ExtractedBrief
  metrics: CampaignSummaryMetrics
  agent_statuses: AgentStatusSummary[]
  trend_topics: TrendTopic[]
  conflicts: AgentConflict[]
  recommendations: CreatorRecommendation[]
  rejected_creators: CreatorRecommendation[]
  baseline_comparison: BaselineComparison
  included_creators: string[]
  excluded_creators: string[]
  executive_explanation: string
  chat_history: ChatMessage[]
  provenance_legend: Record<string, string>
}

export interface CampaignComparisonResponse {
  plan_a: {
    label: string
    budget_inr: number
    strategy: StrategyType
    metrics: CampaignSummaryMetrics
    creators: {
      creator_id: string
      category: string
      allocated_budget_inr: number
      predicted_views: number
      predicted_engagement_rate: number
      audit_status: string
      audit_score: number
    }[]
  }
  plan_b: {
    label: string
    budget_inr: number
    strategy: StrategyType
    metrics: CampaignSummaryMetrics
    creators: {
      creator_id: string
      category: string
      allocated_budget_inr: number
      predicted_views: number
      predicted_engagement_rate: number
      audit_status: string
      audit_score: number
    }[]
  }
  deltas: {
    budget_delta_inr: number
    views_delta: number
    engagements_delta: number
    cpm_delta_inr: number
    audit_delta: number
    shared_creators: string[]
    only_in_a: string[]
    only_in_b: string[]
  }
}

export interface RegressionMetric {
  mae: number
  rmse: number
  r2: number
  log_mae: number
  log_rmse: number
  log_r2: number
  median_ape_pct: number
}

export interface ModelMetricsReport {
  trained_at: string
  best_model_name: string
  split: {
    method: string
    total_rows: number
    train_rows: number
    calibration_rows: number
    test_rows: number
    train_date_range: string
    test_date_range: string
  }
  models: Record<string, RegressionMetric>
  engagement_model: {
    algorithm: string
    mae: number
    r2: number
    recent_avg_baseline_mae: number
  }
  baselines: {
    creator_recent_avg_3: RegressionMetric
    creator_expanding_avg: RegressionMetric
    heuristic_zero_shot_llm_proxy: RegressionMetric & { note?: string }
    live_llm_baseline?: (RegressionMetric & { sample_size: number; source: string }) | null
  }
  comparison_vs_recent_avg: {
    mae_improvement_pct: number
    log_rmse_improvement_pct: number
  }
  interval_calibration: {
    nominal_coverage_pct: number
    method: string
    conformal_empirical_coverage_pct: number
    quantile_gb_empirical_coverage_pct: number
    chosen_empirical_coverage_pct: number
    below_interval_pct: number
    above_interval_pct: number
    median_relative_width: number
  }
  feature_importances: { feature: string; importance: number }[]
  honest_limitations: string[]
}
