import { useEffect, useState } from 'react'
import {
  AlertCircle,
  ArrowLeftRight,
  BarChart3,
  Bot,
  CheckCircle2,
  FolderOpen,
  Home,
  Plus,
  ShieldAlert,
  Sparkles,
  Users,
  Wallet,
} from 'lucide-react'
import { api } from './api/client'
import { AgentsPanel } from './components/AgentsPanel'
import { ApprovalView } from './components/ApprovalView'
import { BudgetCharts } from './components/BudgetCharts'
import { ComparisonView } from './components/ComparisonView'
import { CopilotPanel } from './components/CopilotPanel'
import { CreateCampaignModal } from './components/CreateCampaignModal'
import { CreatorCard } from './components/CreatorCard'
import { LandingView } from './components/LandingView'
import { ProvenanceBadge } from './components/ProvenanceBadge'
import type { CampaignPlan, ModelMetricsReport, StrategyType } from './types'
import { formatCompact, formatINR, formatINRLakhs, formatPct, STRATEGY_LABELS } from './utils/format'

type TabKey = 'overview' | 'creators' | 'analytics' | 'compare' | 'approval'
type SavedCampaignItem = {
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
}

const ACTIVE_CAMPAIGN_KEY = 'sir_active_campaign_id'

export default function App() {
  const [modelMetrics, setModelMetrics] = useState<ModelMetricsReport | null>(null)
  const [campaign, setCampaign] = useState<CampaignPlan | null>(null)
  const [savedCampaigns, setSavedCampaigns] = useState<SavedCampaignItem[]>([])
  const [activeTab, setActiveTab] = useState<TabKey>('overview')
  const [showCreate, setShowCreate] = useState(false)
  const [showRejected, setShowRejected] = useState(false)
  const [loading, setLoading] = useState(false)
  const [chatLoading, setChatLoading] = useState(false)
  const [error, setError] = useState('')
  const [copilotPrefill, setCopilotPrefill] = useState<string>('')
  const [storageBackend, setStorageBackend] = useState<string>('')

  const refreshSavedList = () => {
    api
      .listCampaigns()
      .then((res) => {
        setSavedCampaigns(res.campaigns)
        setStorageBackend(res.storage_backend)
      })
      .catch(() => {})
  }

  useEffect(() => {
    api
      .health()
      .then((h) => setStorageBackend(h.storage_backend))
      .catch(() => {})
    api
      .getModelMetrics()
      .then(setModelMetrics)
      .catch(() => {})
    refreshSavedList()
    const savedId = localStorage.getItem(ACTIVE_CAMPAIGN_KEY)
    if (savedId) {
      api
        .getCampaign(savedId)
        .then((plan) => setCampaign(plan))
        .catch(() => localStorage.removeItem(ACTIVE_CAMPAIGN_KEY))
    }
  }, [])

  const openSavedCampaign = async (id: string) => {
    if (!id) return
    setLoading(true)
    setError('')
    try {
      const plan = await api.getCampaign(id)
      setCampaign(plan)
      localStorage.setItem(ACTIVE_CAMPAIGN_KEY, plan.id)
      setActiveTab('overview')
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not load campaign')
    } finally {
      setLoading(false)
    }
  }

  const createCampaign = async (payload: {
    raw_prompt: string
    budget_inr?: number
    strategy: StrategyType
  }) => {
    setLoading(true)
    setError('')
    try {
      const plan = await api.createCampaign(payload)
      setCampaign(plan)
      localStorage.setItem(ACTIVE_CAMPAIGN_KEY, plan.id)
      refreshSavedList()
      setShowCreate(false)
      setActiveTab('overview')
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not create campaign')
    } finally {
      setLoading(false)
    }
  }

  const handleLaunchDemo = () =>
    createCampaign({
      raw_prompt:
        'We are launching a sunscreen brand for college students with a budget of 10 lakhs.',
      budget_inr: 1_000_000,
      strategy: 'balanced',
    })

  const handleChat = async (message: string) => {
    if (!campaign) return
    setChatLoading(true)
    setError('')
    try {
      const updated = await api.sendChatCommand(campaign.id, message)
      setCampaign(updated)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to process command')
    } finally {
      setChatLoading(false)
    }
  }

  const handleExclude = async (creatorId: string) => {
    if (!campaign) return
    setChatLoading(true)
    setError('')
    try {
      const updated = await api.updateCampaign(campaign.id, {
        add_exclude_creator: creatorId,
      })
      setCampaign(updated)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not remove creator')
    } finally {
      setChatLoading(false)
    }
  }

  const handleInclude = async (creatorId: string) => {
    if (!campaign) return
    setChatLoading(true)
    setError('')
    try {
      const updated = await api.updateCampaign(campaign.id, {
        add_include_creator: creatorId,
      })
      setCampaign(updated)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not pin creator')
    } finally {
      setChatLoading(false)
    }
  }

  const handleQuickStrategy = async (strategy: StrategyType) => {
    if (!campaign) return
    setChatLoading(true)
    setError('')
    try {
      const updated = await api.updateCampaign(campaign.id, { strategy })
      setCampaign(updated)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not update strategy')
    } finally {
      setChatLoading(false)
    }
  }

  const handleQuickBudget = async (budget_inr: number) => {
    if (!campaign) return
    setChatLoading(true)
    setError('')
    try {
      const updated = await api.updateCampaign(campaign.id, { budget_inr })
      setCampaign(updated)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not update budget')
    } finally {
      setChatLoading(false)
    }
  }

  const handleApprove = async (payload: {
    approved_by: string
    notes: string
    acknowledged_disclaimers: boolean
  }) => {
    if (!campaign) return
    setLoading(true)
    setError('')
    try {
      const updated = await api.approveCampaign(campaign.id, payload)
      setCampaign(updated)
      refreshSavedList()
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not approve campaign')
    } finally {
      setLoading(false)
    }
  }

  const handleReopen = async () => {
    if (!campaign) return
    setLoading(true)
    setError('')
    try {
      const updated = await api.reopenCampaign(campaign.id)
      setCampaign(updated)
      refreshSavedList()
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not reopen campaign')
    } finally {
      setLoading(false)
    }
  }

  const handleAskWhy = (creatorId: string, rejected: boolean) => {
    const q = rejected
      ? `Why did you reject ${creatorId}?`
      : `Why did you select ${creatorId}?`
    setCopilotPrefill(q)
    handleChat(q)
  }

  return (
    <div className="min-h-screen flex flex-col bg-slate-50">
      {/* Top Navbar */}
      <header className="sticky top-0 z-40 glass-bar no-print">
        <div className="max-w-[1440px] mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-4">
          <button
            onClick={() => setCampaign(null)}
            className="flex items-center gap-2.5 text-left"
          >
            <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-indigo-600 to-violet-600 text-white flex items-center justify-center shadow-sm">
              <Sparkles className="w-4.5 h-4.5" />
            </div>
            <div>
              <div className="text-sm font-extrabold tracking-tight text-slate-900">
                Spend It Right <span className="text-indigo-600">AI</span>
              </div>
              <div className="text-[10px] font-medium text-slate-500 hidden sm:block">
                AI-Native Influencer Campaign Planner
              </div>
            </div>
          </button>

          <div className="flex items-center gap-2">
            {savedCampaigns.length > 0 && (
              <div className="hidden sm:flex items-center gap-1.5 bg-slate-100 rounded-xl px-2.5 py-1.5">
                <FolderOpen className="w-3.5 h-3.5 text-slate-500 shrink-0" />
                <select
                  aria-label="Open saved campaign"
                  value={campaign?.id || ''}
                  onChange={(e) => openSavedCampaign(e.target.value)}
                  className="bg-transparent text-xs font-semibold text-slate-700 focus:outline-none max-w-[165px]"
                >
                  <option value="">Saved Plans ({savedCampaigns.length})</option>
                  {savedCampaigns.map((sc) => (
                    <option key={sc.id} value={sc.id}>
                      {sc.product.split(' ')[0]} · {formatINRLakhs(sc.total_budget_inr)} ({sc.status})
                    </option>
                  ))}
                </select>
              </div>
            )}
            {storageBackend && (
              <span className="hidden md:inline-flex items-center px-2.5 py-1 rounded-full bg-slate-100 text-slate-600 text-[10px] font-semibold">
                Store: {storageBackend === 'mongodb' ? 'MongoDB Atlas' : 'Local JSON'}
              </span>
            )}
            {campaign && (
              <button
                onClick={() => {
                  setCampaign(null)
                  localStorage.removeItem(ACTIVE_CAMPAIGN_KEY)
                }}
                className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl text-xs font-semibold text-slate-600 hover:bg-slate-100"
              >
                <Home className="w-3.5 h-3.5" /> Home
              </button>
            )}
            <button
              onClick={() => setShowCreate(true)}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-slate-900 hover:bg-indigo-600 text-white text-xs font-semibold transition-colors"
            >
              <Plus className="w-3.5 h-3.5" /> New Campaign
            </button>
          </div>
        </div>
      </header>

      {/* Error Toast */}
      {error && (
        <div className="max-w-[1440px] w-full mx-auto px-4 sm:px-6 pt-3">
          <div className="rounded-xl bg-rose-50 border border-rose-200 px-4 py-2.5 text-xs text-rose-800 flex items-center justify-between gap-3">
            <span className="flex items-center gap-2">
              <AlertCircle className="w-4 h-4 text-rose-600 shrink-0" />
              {error}
            </span>
            <button
              onClick={() => setError('')}
              className="text-rose-700 font-bold hover:underline"
            >
              Dismiss
            </button>
          </div>
        </div>
      )}

      {/* Main Content */}
      <main className="flex-1">
        {!campaign ? (
          <LandingView
            metrics={modelMetrics}
            onLaunchDemo={handleLaunchDemo}
            onOpenCreate={() => setShowCreate(true)}
            isLoading={loading}
          />
        ) : (
          <div className="max-w-[1440px] mx-auto px-4 sm:px-6 py-5">
            {/* Campaign Header Banner */}
            <div className="card-surface p-4 sm:p-5 mb-5 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <span
                    className={`text-[10px] font-bold uppercase px-2.5 py-0.5 rounded-full ${
                      campaign.status === 'approved'
                        ? 'bg-emerald-100 text-emerald-700'
                        : 'bg-indigo-100 text-indigo-700'
                    }`}
                  >
                    {campaign.status === 'approved' ? 'Approved' : 'Active Draft'}
                  </span>
                  <span className="text-[11px] font-medium text-slate-500">
                    Parser: {campaign.brief.parser_mode}
                  </span>
                </div>
                <h1 className="mt-1.5 text-xl font-extrabold text-slate-900">
                  {campaign.brief.product} · {formatINRLakhs(campaign.metrics.total_budget_inr)}
                </h1>
                <p className="text-xs text-slate-600 mt-0.5">
                  Audience: <strong>{campaign.brief.audience}</strong> — &ldquo;
                  {campaign.brief.raw_prompt}&rdquo;
                </p>
              </div>

              {/* Quick Budget & Strategy Controls */}
              <div className="flex flex-wrap items-center gap-2 no-print">
                {[600_000, 1_000_000].map((b) => (
                  <button
                    key={b}
                    disabled={chatLoading}
                    onClick={() => handleQuickBudget(b)}
                    className={`px-3 py-1.5 rounded-xl text-xs font-semibold border transition-colors ${
                      campaign.metrics.total_budget_inr === b
                        ? 'bg-slate-900 text-white border-slate-900'
                        : 'bg-white text-slate-700 border-slate-200 hover:bg-slate-50'
                    }`}
                  >
                    ₹{b / 100_000}L Budget
                  </button>
                ))}
                <select
                  value={campaign.strategy}
                  disabled={chatLoading}
                  onChange={(e) => handleQuickStrategy(e.target.value as StrategyType)}
                  className="rounded-xl border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-800"
                >
                  {Object.entries(STRATEGY_LABELS).map(([k, v]) => (
                    <option key={k} value={k}>
                      Strategy: {v.label}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            {/* KPI Strip */}
            <div className="grid grid-cols-2 md:grid-cols-4 xl:grid-cols-6 gap-3 mb-5">
              <div className="card-surface p-3.5">
                <div className="flex items-center justify-between">
                  <span className="text-[10px] font-semibold uppercase text-slate-500">Allocated</span>
                  <Wallet className="w-3.5 h-3.5 text-indigo-500" />
                </div>
                <div className="mt-1 text-base font-extrabold text-slate-900">
                  {formatINR(campaign.metrics.allocated_budget_inr)}
                </div>
                <div className="text-[10px] text-emerald-700 font-medium">
                  {campaign.metrics.utilization_pct}% of {formatINRLakhs(campaign.metrics.total_budget_inr)}
                </div>
              </div>

              <div className="card-surface p-3.5">
                <div className="text-[10px] font-semibold uppercase text-slate-500">Remaining</div>
                <div className="mt-1 text-base font-extrabold text-slate-900">
                  {formatINR(campaign.metrics.remaining_budget_inr)}
                </div>
                <div className="text-[10px] text-slate-500">Budget cap enforced</div>
              </div>

              <div className="card-surface p-3.5">
                <div className="flex items-center justify-between gap-1">
                  <span className="text-[10px] font-semibold uppercase text-slate-500">Pred. Views</span>
                  <ProvenanceBadge type="predicted" label="ML" />
                </div>
                <div className="mt-1 text-base font-extrabold text-indigo-700">
                  {formatCompact(campaign.metrics.predicted_views_expected)}
                </div>
                <div className="text-[10px] text-slate-500">
                  {formatCompact(campaign.metrics.predicted_views_low)}–
                  {formatCompact(campaign.metrics.predicted_views_high)}
                </div>
              </div>

              <div className="card-surface p-3.5">
                <div className="flex items-center justify-between gap-1">
                  <span className="text-[10px] font-semibold uppercase text-slate-500">Engagements</span>
                  <ProvenanceBadge type="predicted" label="ML" />
                </div>
                <div className="mt-1 text-base font-extrabold text-emerald-700">
                  {formatCompact(campaign.metrics.predicted_engagements)}
                </div>
                <div className="text-[10px] text-slate-500">
                  {formatPct(campaign.metrics.blended_engagement_rate)} blended ER
                </div>
              </div>

              <div className="card-surface p-3.5">
                <div className="flex items-center justify-between">
                  <span className="text-[10px] font-semibold uppercase text-slate-500">Creators</span>
                  <Users className="w-3.5 h-3.5 text-slate-400" />
                </div>
                <div className="mt-1 text-base font-extrabold text-slate-900">
                  {campaign.metrics.recommended_creator_count} selected
                </div>
                <div className="text-[10px] text-slate-500">
                  {campaign.metrics.flagged_excluded_count} flagged blocked
                </div>
              </div>

              <div className="card-surface p-3.5">
                <div className="flex items-center justify-between">
                  <span className="text-[10px] font-semibold uppercase text-slate-500">Trust / Conf</span>
                  <ShieldAlert className="w-3.5 h-3.5 text-amber-500" />
                </div>
                <div className="mt-1 text-base font-extrabold text-slate-900">
                  {campaign.metrics.avg_audit_score.toFixed(0)}/100
                </div>
                <div className="text-[10px] text-slate-500">
                  {campaign.metrics.confidence_label} conf · {campaign.metrics.audit_warning_count} warn
                </div>
              </div>
            </div>

            {/* Workspace Grid: Main Tabs + Persistent Copilot */}
            <div className="grid lg:grid-cols-12 gap-5">
              <div className="lg:col-span-8 xl:col-span-8 space-y-5">
                {/* Tabs */}
                <div className="flex gap-1.5 overflow-x-auto pb-1 no-print">
                  {[
                    { key: 'overview', label: '3-Agent Overview', Icon: Bot },
                    { key: 'creators', label: `Creators (${campaign.recommendations.length})`, Icon: Users },
                    { key: 'analytics', label: 'Budget & ML Tests', Icon: BarChart3 },
                    { key: 'compare', label: 'Compare Plans', Icon: ArrowLeftRight },
                    { key: 'approval', label: 'Approve Brief', Icon: CheckCircle2 },
                  ].map((t) => (
                    <button
                      key={t.key}
                      onClick={() => setActiveTab(t.key as TabKey)}
                      className={`shrink-0 inline-flex items-center gap-1.5 px-4 py-2 rounded-xl text-xs font-semibold transition-all ${
                        activeTab === t.key
                          ? 'bg-slate-900 text-white shadow-sm'
                          : 'bg-white border border-slate-200 text-slate-600 hover:bg-slate-100'
                      }`}
                    >
                      <t.Icon className="w-3.5 h-3.5" />
                      {t.label}
                    </button>
                  ))}
                </div>

                {/* Tab Content */}
                {activeTab === 'overview' && (
                  <div className="space-y-5">
                    <AgentsPanel
                      agents={campaign.agent_statuses}
                      conflicts={campaign.conflicts}
                      trends={campaign.trend_topics}
                    />
                    <div>
                      <div className="flex items-center justify-between mb-3">
                        <h2 className="text-sm font-bold text-slate-900">
                          Top Recommended Creators
                        </h2>
                        <button
                          onClick={() => setActiveTab('creators')}
                          className="text-xs font-semibold text-indigo-600 hover:underline"
                        >
                          View all {campaign.recommendations.length} selected →
                        </button>
                      </div>
                      <div className="grid gap-4">
                        {campaign.recommendations.slice(0, 3).map((c) => (
                          <CreatorCard
                            key={c.creator_id}
                            creator={c}
                            onExclude={handleExclude}
                            onInclude={handleInclude}
                            onAskWhy={handleAskWhy}
                            disabled={chatLoading}
                          />
                        ))}
                      </div>
                    </div>
                  </div>
                )}

                {activeTab === 'creators' && (
                  <div className="space-y-4">
                    <div className="flex items-center justify-between">
                      <h2 className="text-sm font-bold text-slate-900">
                        {showRejected
                          ? `Excluded & Flagged Creators (${campaign.rejected_creators.length})`
                          : `Selected Creators (${campaign.recommendations.length})`}
                      </h2>
                      <div className="flex gap-1.5">
                        <button
                          onClick={() => setShowRejected(false)}
                          className={`px-3 py-1.5 rounded-lg text-xs font-semibold ${
                            !showRejected
                              ? 'bg-indigo-600 text-white'
                              : 'bg-white border border-slate-200 text-slate-600'
                          }`}
                        >
                          Selected ({campaign.recommendations.length})
                        </button>
                        <button
                          onClick={() => setShowRejected(true)}
                          className={`px-3 py-1.5 rounded-lg text-xs font-semibold ${
                            showRejected
                              ? 'bg-rose-600 text-white'
                              : 'bg-white border border-slate-200 text-slate-600'
                          }`}
                        >
                          Excluded / Flagged ({campaign.rejected_creators.length})
                        </button>
                      </div>
                    </div>

                    <div className="grid gap-4">
                      {(showRejected ? campaign.rejected_creators : campaign.recommendations).map(
                        (c) => (
                          <CreatorCard
                            key={c.creator_id}
                            creator={c}
                            onExclude={handleExclude}
                            onInclude={handleInclude}
                            onAskWhy={handleAskWhy}
                            disabled={chatLoading}
                          />
                        ),
                      )}
                    </div>
                  </div>
                )}

                {activeTab === 'analytics' && (
                  <BudgetCharts campaign={campaign} modelMetrics={modelMetrics} />
                )}

                {activeTab === 'compare' && <ComparisonView campaign={campaign} />}

                {activeTab === 'approval' && (
                  <ApprovalView
                    campaign={campaign}
                    onApprove={handleApprove}
                    onReopen={handleReopen}
                    isLoading={loading}
                  />
                )}
              </div>

              {/* Persistent Natural Language Campaign Assistant */}
              <div className="lg:col-span-4 xl:col-span-4 no-print">
                <CopilotPanel
                  messages={campaign.chat_history}
                  onSend={handleChat}
                  isLoading={chatLoading}
                  prefill={copilotPrefill}
                  onPrefillConsumed={() => setCopilotPrefill('')}
                />
              </div>
            </div>
          </div>
        )}
      </main>

      <CreateCampaignModal
        open={showCreate}
        onClose={() => setShowCreate(false)}
        onSubmit={createCampaign}
        isLoading={loading}
      />
    </div>
  )
}
