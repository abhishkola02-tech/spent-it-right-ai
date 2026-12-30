import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import type { CampaignPlan, ModelMetricsReport } from '../types'
import { formatCompact, formatINR } from '../utils/format'
import { ProvenanceBadge } from './ProvenanceBadge'

const COLORS = ['#4f46e5', '#7c3aed', '#0ea5e9', '#10b981', '#f59e0b', '#ec4899', '#64748b', '#14b8a6']

interface Props {
  campaign: CampaignPlan
  modelMetrics: ModelMetricsReport | null
}

export function BudgetCharts({ campaign, modelMetrics }: Props) {
  const pieData = [
    ...campaign.recommendations.map((c) => ({
      name: c.creator_id,
      value: c.allocated_budget_inr,
    })),
    ...(campaign.metrics.remaining_budget_inr > 0
      ? [{ name: 'Unallocated', value: campaign.metrics.remaining_budget_inr }]
      : []),
  ]

  const bc = campaign.baseline_comparison
  const baselineChart = [
    {
      metric: 'Pred. Views',
      AI: Math.round(bc.ai_predicted_views),
      Baseline: Math.round(bc.baseline_predicted_views),
    },
  ]
  const engChart = [
    {
      metric: 'Pred. Engagements',
      AI: Math.round(bc.ai_predicted_engagements),
      Baseline: Math.round(bc.baseline_predicted_engagements),
    },
  ]

  return (
    <div className="space-y-5">
      {/* Budget Split + Baseline Comparison */}
      <div className="grid lg:grid-cols-2 gap-5">
        <div className="card-surface p-5">
          <div className="flex items-center justify-between gap-2 mb-3">
            <div>
              <h3 className="text-sm font-bold text-slate-900">Budget Allocation Breakdown</h3>
              <p className="text-xs text-slate-500">
                Strict cap enforced: {formatINR(campaign.metrics.allocated_budget_inr)} /{' '}
                {formatINR(campaign.metrics.total_budget_inr)}
              </p>
            </div>
            <ProvenanceBadge type="simulated" label="Simulated Fees" />
          </div>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={pieData}
                  dataKey="value"
                  nameKey="name"
                  innerRadius={58}
                  outerRadius={92}
                  paddingAngle={2}
                >
                  {pieData.map((entry, idx) => (
                    <Cell
                      key={entry.name}
                      fill={entry.name === 'Unallocated' ? '#cbd5e1' : COLORS[idx % COLORS.length]}
                    />
                  ))}
                </Pie>
                <Tooltip formatter={(val: number) => [formatINR(val), 'Budget']} />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="mt-2 flex flex-wrap gap-2">
            {pieData.map((d, idx) => (
              <span
                key={d.name}
                className="inline-flex items-center gap-1.5 text-[11px] text-slate-700 bg-slate-50 border border-slate-100 rounded-full px-2.5 py-0.5"
              >
                <span
                  className="w-2 h-2 rounded-full"
                  style={{
                    backgroundColor:
                      d.name === 'Unallocated' ? '#cbd5e1' : COLORS[idx % COLORS.length],
                  }}
                />
                {d.name}: {formatINR(d.value)}
              </span>
            ))}
          </div>
        </div>

        <div className="card-surface p-5">
          <div className="flex items-center justify-between gap-2 mb-2">
            <div>
              <h3 className="text-sm font-bold text-slate-900">
                AI Plan vs. Most-Followed Baseline
              </h3>
              <p className="text-xs text-slate-500">Same budget & simulated creator pricing</p>
            </div>
            <ProvenanceBadge type="estimated" />
          </div>
          <p className="text-xs text-slate-600 mb-4 leading-relaxed">{bc.summary}</p>
          <div className="grid grid-cols-2 gap-3 h-44">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={baselineChart}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="metric" tick={{ fontSize: 11 }} />
                <YAxis tickFormatter={(v) => formatCompact(Number(v))} tick={{ fontSize: 10 }} width={48} />
                <Tooltip formatter={(v: number) => [formatCompact(v), '']} />
                <Bar dataKey="AI" name="Spend It Right AI" fill="#4f46e5" radius={[6, 6, 0, 0]} />
                <Bar dataKey="Baseline" name="Most-Followed" fill="#94a3b8" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={engChart}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="metric" tick={{ fontSize: 11 }} />
                <YAxis tickFormatter={(v) => formatCompact(Number(v))} tick={{ fontSize: 10 }} width={44} />
                <Tooltip formatter={(v: number) => [formatCompact(v), '']} />
                <Bar dataKey="AI" name="Spend It Right AI" fill="#10b981" radius={[6, 6, 0, 0]} />
                <Bar dataKey="Baseline" name="Most-Followed" fill="#94a3b8" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <div className="mt-3 grid grid-cols-3 gap-2 text-center">
            <div className="rounded-xl bg-indigo-50 p-2">
              <div className="text-[10px] text-indigo-700 font-semibold uppercase">Views Lift</div>
              <div className="text-sm font-extrabold text-indigo-900">
                {bc.views_delta_pct > 0 ? '+' : ''}
                {bc.views_delta_pct}%
              </div>
            </div>
            <div className="rounded-xl bg-emerald-50 p-2">
              <div className="text-[10px] text-emerald-700 font-semibold uppercase">Engagement Lift</div>
              <div className="text-sm font-extrabold text-emerald-900">
                {bc.engagements_delta_pct > 0 ? '+' : ''}
                {bc.engagements_delta_pct}%
              </div>
            </div>
            <div className="rounded-xl bg-slate-100 p-2">
              <div className="text-[10px] text-slate-600 font-semibold uppercase">Audit Score Δ</div>
              <div className="text-sm font-extrabold text-slate-900">
                {bc.audit_delta_points > 0 ? '+' : ''}
                {bc.audit_delta_points} pts
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* ML 4-Test Chronological Validation Report */}
      {modelMetrics && (
        <div className="card-surface p-5">
          <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
            <div>
              <h3 className="text-sm font-bold text-slate-900">
                Influencer Intel — Honest 4-Test Chronological Validation
              </h3>
              <p className="text-xs text-slate-500">
                Trained on {modelMetrics.split.train_rows.toLocaleString()} older posts (
                {modelMetrics.split.train_date_range}) · Tested on{' '}
                {modelMetrics.split.test_rows.toLocaleString()} unseen newer posts (
                {modelMetrics.split.test_date_range})
              </p>
            </div>
            <ProvenanceBadge type="observed" label="Real Test Results" />
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-xs border-collapse">
              <thead>
                <tr className="border-b border-slate-200 text-left text-slate-500 uppercase tracking-wide text-[10px]">
                  <th className="py-2 pr-4">Model / Baseline</th>
                  <th className="py-2 px-3">MAE (Views)</th>
                  <th className="py-2 px-3">RMSE (Views)</th>
                  <th className="py-2 px-3">Raw R²</th>
                  <th className="py-2 px-3">Log-R²</th>
                  <th className="py-2 px-3">Median APE</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {Object.entries(modelMetrics.models).map(([name, m]) => (
                  <tr
                    key={name}
                    className={name === modelMetrics.best_model_name ? 'bg-indigo-50/60 font-semibold' : ''}
                  >
                    <td className="py-2 pr-4 text-slate-900">
                      {name}{' '}
                      {name === modelMetrics.best_model_name && (
                        <span className="ml-1 text-[10px] px-1.5 py-0.5 rounded bg-indigo-600 text-white">
                          Selected
                        </span>
                      )}
                    </td>
                    <td className="py-2 px-3">{formatCompact(m.mae)}</td>
                    <td className="py-2 px-3">{formatCompact(m.rmse)}</td>
                    <td className="py-2 px-3">{m.r2.toFixed(3)}</td>
                    <td className="py-2 px-3">{m.log_r2.toFixed(3)}</td>
                    <td className="py-2 px-3">{m.median_ape_pct.toFixed(1)}%</td>
                  </tr>
                ))}
                <tr className="bg-slate-50/80">
                  <td className="py-2 pr-4 text-slate-700">Baseline: Creator Recent 3-Post Avg</td>
                  <td className="py-2 px-3">{formatCompact(modelMetrics.baselines.creator_recent_avg_3.mae)}</td>
                  <td className="py-2 px-3">{formatCompact(modelMetrics.baselines.creator_recent_avg_3.rmse)}</td>
                  <td className="py-2 px-3">{modelMetrics.baselines.creator_recent_avg_3.r2.toFixed(3)}</td>
                  <td className="py-2 px-3">{modelMetrics.baselines.creator_recent_avg_3.log_r2.toFixed(3)}</td>
                  <td className="py-2 px-3">{modelMetrics.baselines.creator_recent_avg_3.median_ape_pct.toFixed(1)}%</td>
                </tr>
                <tr className="bg-amber-50/50">
                  <td className="py-2 pr-4 text-amber-900">Baseline: Zero-Shot Heuristic (LLM Proxy)</td>
                  <td className="py-2 px-3">{formatCompact(modelMetrics.baselines.heuristic_zero_shot_llm_proxy.mae)}</td>
                  <td className="py-2 px-3">{formatCompact(modelMetrics.baselines.heuristic_zero_shot_llm_proxy.rmse)}</td>
                  <td className="py-2 px-3">{modelMetrics.baselines.heuristic_zero_shot_llm_proxy.r2.toFixed(3)}</td>
                  <td className="py-2 px-3">{modelMetrics.baselines.heuristic_zero_shot_llm_proxy.log_r2.toFixed(3)}</td>
                  <td className="py-2 px-3">{modelMetrics.baselines.heuristic_zero_shot_llm_proxy.median_ape_pct.toFixed(1)}%</td>
                </tr>
              </tbody>
            </table>
          </div>

          <div className="mt-4 grid sm:grid-cols-2 gap-3 text-xs">
            <div className="rounded-xl bg-emerald-50 border border-emerald-200 p-3">
              <div className="font-bold text-emerald-900">
                Test 4 — 80% Prediction Interval Coverage
              </div>
              <p className="mt-1 text-emerald-800">
                Method: <strong>{modelMetrics.interval_calibration.method.replace('_', ' ')}</strong> ·
                Claimed: <strong>80.0%</strong> · Actual on unseen future posts:{' '}
                <strong>{modelMetrics.interval_calibration.chosen_empirical_coverage_pct.toFixed(1)}%</strong>{' '}
                (below: {modelMetrics.interval_calibration.below_interval_pct}%, above:{' '}
                {modelMetrics.interval_calibration.above_interval_pct}%)
              </p>
            </div>
            <div className="rounded-xl bg-slate-50 border border-slate-200 p-3">
              <div className="font-bold text-slate-900">Engagement Model & Honest Limitations</div>
              <p className="mt-1 text-slate-600 leading-relaxed">
                Engagement rate model ({modelMetrics.engagement_model.algorithm}): R²=
                <strong>{modelMetrics.engagement_model.r2.toFixed(3)}</strong>, MAE=
                <strong>{(modelMetrics.engagement_model.mae * 100).toFixed(2)}%</strong> vs. creator recent-avg MAE=
                <strong>{(modelMetrics.engagement_model.recent_avg_baseline_mae * 100).toFixed(2)}%</strong>{' '}
                (slightly behind simple average). {modelMetrics.honest_limitations[1]}
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
