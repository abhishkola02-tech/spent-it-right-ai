import { useEffect, useState } from 'react'
import { ArrowLeftRight, RefreshCw } from 'lucide-react'
import { api } from '../api/client'
import type { CampaignComparisonResponse, CampaignPlan, StrategyType } from '../types'
import { formatCompact, formatINR, STRATEGY_LABELS } from '../utils/format'

interface Props {
  campaign: CampaignPlan
}

export function ComparisonView({ campaign }: Props) {
  const [budgetB, setBudgetB] = useState(
    campaign.metrics.total_budget_inr >= 900_000 ? 600_000 : 1_000_000,
  )
  const [strategyB, setStrategyB] = useState<StrategyType>('affordable')
  const [result, setResult] = useState<CampaignComparisonResponse | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const runCompare = async () => {
    setLoading(true)
    setError('')
    try {
      const res = await api.comparePlans(campaign.id, {
        budget_a: campaign.metrics.total_budget_inr,
        strategy_a: campaign.strategy,
        budget_b: budgetB,
        strategy_b: strategyB,
      })
      setResult(res)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Comparison failed')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    runCompare()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [campaign.id, campaign.metrics.total_budget_inr, campaign.strategy])

  return (
    <div className="space-y-5">
      <div className="card-surface p-5">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <h3 className="text-base font-bold text-slate-900 flex items-center gap-2">
              <ArrowLeftRight className="w-4 h-4 text-indigo-600" />
              Compare Two Campaign Plans
            </h3>
            <p className="text-xs text-slate-500 mt-0.5">
              Compare your current plan against an alternative budget or optimization strategy.
            </p>
          </div>
          <div className="flex flex-wrap items-end gap-3">
            <div>
              <label className="block text-[10px] font-semibold uppercase text-slate-500 mb-1">
                Plan B Budget (INR)
              </label>
              <input
                type="number"
                min={50000}
                step={50000}
                value={budgetB}
                onChange={(e) => setBudgetB(Number(e.target.value))}
                className="w-36 rounded-xl border border-slate-300 px-3 py-2 text-xs font-semibold"
              />
            </div>
            <div>
              <label className="block text-[10px] font-semibold uppercase text-slate-500 mb-1">
                Plan B Strategy
              </label>
              <select
                value={strategyB}
                onChange={(e) => setStrategyB(e.target.value as StrategyType)}
                className="rounded-xl border border-slate-300 px-3 py-2 text-xs font-semibold bg-white"
              >
                {Object.entries(STRATEGY_LABELS).map(([k, v]) => (
                  <option key={k} value={k}>
                    {v.label}
                  </option>
                ))}
              </select>
            </div>
            <button
              onClick={runCompare}
              disabled={loading}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold disabled:opacity-60"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
              Compare
            </button>
          </div>
        </div>
        {error && <p className="mt-3 text-xs text-rose-600">{error}</p>}
      </div>

      {result && (
        <div className="grid md:grid-cols-2 gap-4">
          {[result.plan_a, result.plan_b].map((plan, idx) => (
            <div
              key={idx}
              className={`card-surface p-5 border-2 ${idx === 0 ? 'border-indigo-200' : 'border-emerald-200'}`}
            >
              <div className="flex items-center justify-between gap-2">
                <span
                  className={`text-[10px] font-bold uppercase px-2 py-0.5 rounded-full ${
                    idx === 0 ? 'bg-indigo-100 text-indigo-700' : 'bg-emerald-100 text-emerald-700'
                  }`}
                >
                  {idx === 0 ? 'Current Plan A' : 'Alternative Plan B'}
                </span>
                <span className="text-xs font-bold text-slate-800">{plan.label}</span>
              </div>

              <div className="mt-4 grid grid-cols-2 gap-2.5 text-xs">
                <div className="bg-slate-50 rounded-xl p-3">
                  <div className="text-[10px] text-slate-500 uppercase">Allocated</div>
                  <div className="text-sm font-extrabold text-slate-900">
                    {formatINR(plan.metrics.allocated_budget_inr)}
                  </div>
                </div>
                <div className="bg-slate-50 rounded-xl p-3">
                  <div className="text-[10px] text-slate-500 uppercase">Creators</div>
                  <div className="text-sm font-extrabold text-slate-900">
                    {plan.metrics.recommended_creator_count}
                  </div>
                </div>
                <div className="bg-slate-50 rounded-xl p-3">
                  <div className="text-[10px] text-slate-500 uppercase">Pred. Views</div>
                  <div className="text-sm font-extrabold text-indigo-700">
                    {formatCompact(plan.metrics.predicted_views_expected)}
                  </div>
                </div>
                <div className="bg-slate-50 rounded-xl p-3">
                  <div className="text-[10px] text-slate-500 uppercase">Pred. Engagements</div>
                  <div className="text-sm font-extrabold text-emerald-700">
                    {formatCompact(plan.metrics.predicted_engagements)}
                  </div>
                </div>
                <div className="bg-slate-50 rounded-xl p-3">
                  <div className="text-[10px] text-slate-500 uppercase">Blended CPM</div>
                  <div className="text-sm font-extrabold text-slate-900">
                    ₹{Math.round(plan.metrics.blended_cpm_inr)}
                  </div>
                </div>
                <div className="bg-slate-50 rounded-xl p-3">
                  <div className="text-[10px] text-slate-500 uppercase">Avg Audit Score</div>
                  <div className="text-sm font-extrabold text-slate-900">
                    {plan.metrics.avg_audit_score.toFixed(1)}/100
                  </div>
                </div>
              </div>

              <div className="mt-4">
                <div className="text-[10px] font-semibold uppercase text-slate-500 mb-2">
                  Selected Creators
                </div>
                <div className="space-y-1.5 max-h-48 overflow-y-auto">
                  {plan.creators.map((c) => (
                    <div
                      key={c.creator_id}
                      className="flex items-center justify-between text-xs bg-slate-50 px-3 py-1.5 rounded-lg"
                    >
                      <span className="font-semibold text-slate-800">
                        {c.creator_id}{' '}
                        <span className="font-normal text-slate-500">({c.category})</span>
                      </span>
                      <span className="font-bold text-slate-700">
                        {formatINR(c.allocated_budget_inr)}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          ))}

          {/* Delta Bar */}
          <div className="md:col-span-2 card-surface p-4 bg-slate-900 text-white border-0 flex flex-wrap items-center justify-between gap-4 text-xs">
            <div className="font-bold text-indigo-300 uppercase tracking-wide">
              Plan B vs Plan A Delta
            </div>
            <div className="flex flex-wrap gap-5">
              <span>
                Budget:{' '}
                <strong className="text-white">
                  {result.deltas.budget_delta_inr >= 0 ? '+' : ''}
                  {formatINR(result.deltas.budget_delta_inr)}
                </strong>
              </span>
              <span>
                Views:{' '}
                <strong className="text-indigo-300">
                  {result.deltas.views_delta >= 0 ? '+' : ''}
                  {formatCompact(result.deltas.views_delta)}
                </strong>
              </span>
              <span>
                Engagements:{' '}
                <strong className="text-emerald-300">
                  {result.deltas.engagements_delta >= 0 ? '+' : ''}
                  {formatCompact(result.deltas.engagements_delta)}
                </strong>
              </span>
              <span>
                Audit:{' '}
                <strong className="text-amber-300">
                  {result.deltas.audit_delta >= 0 ? '+' : ''}
                  {result.deltas.audit_delta} pts
                </strong>
              </span>
              <span>
                Shared creators: <strong>{result.deltas.shared_creators.length}</strong>
              </span>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
