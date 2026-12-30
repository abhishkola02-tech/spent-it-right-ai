import type {
  CampaignComparisonResponse,
  CampaignPlan,
  ModelMetricsReport,
  StrategyType,
} from '../types'

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(path, {
    headers: { 'Content-Type': 'application/json', ...(options?.headers || {}) },
    ...options,
  })
  if (!res.ok) {
    let detail = `Request failed (${res.status})`
    try {
      const err = await res.json()
      detail = err.detail || detail
    } catch {
      // ignore json parse error
    }
    throw new Error(detail)
  }
  return res.json() as Promise<T>
}

export const api = {
  health: () =>
    request<{
      status: string
      storage_backend: string
      dataset_ready: boolean
      ml_model_ready: boolean
      llm_enhanced_mode: boolean
    }>('/health'),

  getModelMetrics: () => request<ModelMetricsReport>('/api/model/metrics'),

  listCampaigns: () =>
    request<{
      campaigns: {
        id: string
        updated_at: string
        status: string
        strategy: StrategyType
        product: string
        audience: string
        total_budget_inr: number
        allocated_budget_inr: number
        recommended_creator_count: number
        predicted_views_expected: number
      }[]
      storage_backend: string
    }>('/api/campaigns'),

  createCampaign: (payload: {
    raw_prompt: string
    budget_inr?: number
    strategy: StrategyType
  }) =>
    request<CampaignPlan>('/api/campaigns', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  getCampaign: (id: string) => request<CampaignPlan>(`/api/campaigns/${id}`),

  updateCampaign: (
    id: string,
    payload: Partial<{
      budget_inr: number
      strategy: StrategyType
      add_include_creator: string
      remove_include_creator: string
      add_exclude_creator: string
      remove_exclude_creator: string
    }>,
  ) =>
    request<CampaignPlan>(`/api/campaigns/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),

  sendChatCommand: (id: string, message: string) =>
    request<CampaignPlan>(`/api/campaigns/${id}/chat`, {
      method: 'POST',
      body: JSON.stringify({ message }),
    }),

  comparePlans: (
    id: string,
    payload: {
      budget_a?: number
      strategy_a?: StrategyType
      budget_b: number
      strategy_b: StrategyType
    },
  ) =>
    request<CampaignComparisonResponse>(`/api/campaigns/${id}/compare`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  approveCampaign: (
    id: string,
    payload: { approved_by: string; notes: string; acknowledged_disclaimers: boolean },
  ) =>
    request<CampaignPlan>(`/api/campaigns/${id}/approve`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  reopenCampaign: (id: string) =>
    request<CampaignPlan>(`/api/campaigns/${id}/reopen`, {
      method: 'POST',
    }),

  deleteCampaign: (id: string) =>
    request<{ deleted: boolean; id: string }>(`/api/campaigns/${id}`, {
      method: 'DELETE',
    }),
}
