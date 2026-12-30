import { useState } from 'react'
import {
  AlertTriangle,
  ChevronDown,
  ChevronUp,
  HelpCircle,
  Plus,
  ShieldAlert,
  ShieldCheck,
  Trash2,
  TrendingDown,
  TrendingUp,
} from 'lucide-react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import type { CreatorRecommendation } from '../types'
import { formatCompact, formatINR, formatPct } from '../utils/format'
import { ProvenanceBadge } from './ProvenanceBadge'

interface Props {
  creator: CreatorRecommendation
  onExclude: (creatorId: string) => void
  onInclude: (creatorId: string) => void
  onAskWhy: (creatorId: string, rejected: boolean) => void
  disabled?: boolean
}

export function CreatorCard({ creator, onExclude, onInclude, onAskWhy, disabled }: Props) {
  const [expanded, setExpanded] = useState(false)

  const auditBadge =
    creator.audit_status === 'Low Risk'
      ? { bg: 'bg-emerald-50 text-emerald-700 border-emerald-200', Icon: ShieldCheck }
      : creator.audit_status === 'Needs Review'
        ? { bg: 'bg-amber-50 text-amber-700 border-amber-200', Icon: ShieldAlert }
        : { bg: 'bg-rose-50 text-rose-700 border-rose-200', Icon: AlertTriangle }
  const AuditIcon = auditBadge.Icon

  const rangeMin = creator.predicted_views.low
  const rangeMax = Math.max(creator.predicted_views.high, rangeMin + 1)
  const expectedPos = Math.min(
    95,
    Math.max(5, ((creator.predicted_views.expected - rangeMin) / (rangeMax - rangeMin)) * 100),
  )

  const chartData = [
    ...creator.recent_posts.slice(-6).map((p, i) => ({
      label: p.post_date.slice(5) || `P${i + 1}`,
      views: p.views,
      isPred: false,
    })),
    {
      label: 'Pred',
      views: Math.round(creator.predicted_views.expected),
      isPred: true,
    },
  ]

  return (
    <div
      className={`card-surface p-5 transition-all ${
        creator.selected ? 'border-slate-200/90' : 'opacity-90 border-slate-200/60 bg-slate-50/40'
      }`}
    >
      {/* Header */}
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <div className="flex items-center gap-2">
            <h3 className="text-base font-bold text-slate-900">{creator.creator_id}</h3>
            <span className="text-xs font-medium px-2 py-0.5 rounded-full bg-slate-100 text-slate-600">
              {creator.category}
            </span>
            {creator.is_pinned && (
              <span className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-indigo-100 text-indigo-700">
                Pinned
              </span>
            )}
          </div>
          <div className="mt-1 flex flex-wrap items-center gap-2 text-[11px] text-slate-500">
            <span>{creator.post_count} observed posts</span>
            <span>·</span>
            <span>Score {creator.combined_score.toFixed(1)}/100</span>
            <span>·</span>
            <span>Confidence: {creator.confidence_level} ({creator.confidence_score.toFixed(0)})</span>
          </div>
        </div>

        <span
          className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-semibold border ${auditBadge.bg}`}
        >
          <AuditIcon className="w-3.5 h-3.5" />
          {creator.audit_status} ({creator.audit_score.toFixed(0)})
        </span>
      </div>

      {/* Key Metrics Grid */}
      <div className="mt-4 grid grid-cols-2 sm:grid-cols-4 gap-2.5">
        <div className="bg-slate-50 rounded-xl p-2.5">
          <div className="flex items-center justify-between gap-1">
            <span className="text-[10px] font-semibold text-slate-500 uppercase">Pred Views</span>
            <ProvenanceBadge type="predicted" label="ML" />
          </div>
          <div className="mt-1 text-sm font-extrabold text-slate-900">
            {formatCompact(creator.predicted_views.expected)}
          </div>
          <div className="mt-0.5 inline-flex items-center gap-0.5 text-[10px] font-medium text-slate-600">
            {creator.lift_vs_history_pct >= 0 ? (
              <TrendingUp className="w-3 h-3 text-emerald-600" />
            ) : (
              <TrendingDown className="w-3 h-3 text-rose-500" />
            )}
            {creator.lift_vs_history_pct > 0 ? '+' : ''}
            {creator.lift_vs_history_pct}% vs avg
          </div>
        </div>

        <div className="bg-slate-50 rounded-xl p-2.5">
          <div className="flex items-center justify-between gap-1">
            <span className="text-[10px] font-semibold text-slate-500 uppercase">Engagement</span>
            <ProvenanceBadge type="predicted" label="ML" />
          </div>
          <div className="mt-1 text-sm font-extrabold text-slate-900">
            {formatPct(creator.predicted_engagement_rate)}
          </div>
          <div className="mt-0.5 text-[10px] text-slate-500">
            ~{formatCompact(creator.predicted_engagements)} actions
          </div>
        </div>

        <div className="bg-slate-50 rounded-xl p-2.5">
          <div className="flex items-center justify-between gap-1">
            <span className="text-[10px] font-semibold text-slate-500 uppercase">Hist Avg</span>
            <ProvenanceBadge type="observed" label="Obs" />
          </div>
          <div className="mt-1 text-sm font-extrabold text-slate-900">
            {formatCompact(creator.historical_avg_views)}
          </div>
          <div className="mt-0.5 text-[10px] text-slate-500">
            ER {formatPct(creator.historical_avg_engagement_rate)}
          </div>
        </div>

        <div className="bg-amber-50/70 border border-amber-200/70 rounded-xl p-2.5">
          <div className="flex items-center justify-between gap-1">
            <span className="text-[10px] font-semibold text-amber-800 uppercase">Est. Fee</span>
            <ProvenanceBadge type="simulated" label="Sim" />
          </div>
          <div className="mt-1 text-sm font-extrabold text-slate-900">
            {formatINR(creator.simulated_price_inr)}
          </div>
          <div className="mt-0.5 text-[10px] text-amber-800">
            CPM ₹{Math.round(creator.cost_per_thousand_predicted_views)}
          </div>
        </div>
      </div>

      {/* 80% Prediction Range Bar */}
      <div className="mt-3.5">
        <div className="flex items-center justify-between text-[11px] text-slate-500 mb-1">
          <span>80% Prediction Interval (Low – Expected – High)</span>
          <span className="font-medium text-slate-700">
            {formatCompact(creator.predicted_views.low)} —{' '}
            <strong className="text-indigo-700">{formatCompact(creator.predicted_views.expected)}</strong> —{' '}
            {formatCompact(creator.predicted_views.high)}
          </span>
        </div>
        <div className="relative h-2 bg-slate-100 rounded-full overflow-hidden">
          <div className="absolute inset-0 bg-gradient-to-r from-indigo-200 via-indigo-400 to-violet-300 rounded-full" />
          <div
            className="absolute top-0 bottom-0 w-1 bg-slate-900 rounded-full"
            style={{ left: `${expectedPos}%` }}
            title="Expected prediction"
          />
        </div>
      </div>

      {/* Conflict Alert */}
      {creator.conflict_note && (
        <div className="mt-3 rounded-xl bg-amber-50 border border-amber-200 px-3 py-2 text-xs text-amber-900 flex items-start gap-2">
          <AlertTriangle className="w-3.5 h-3.5 text-amber-600 mt-0.5 shrink-0" />
          <span>{creator.conflict_note}</span>
        </div>
      )}

      {/* Explanation */}
      <p className="mt-3 text-xs text-slate-600 leading-relaxed">{creator.selection_reason}</p>

      {/* Action Bar */}
      <div className="mt-4 pt-3 border-t border-slate-100 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <button
            onClick={() => setExpanded((v) => !v)}
            className="inline-flex items-center gap-1 text-xs font-semibold text-indigo-600 hover:text-indigo-800 px-2.5 py-1.5 rounded-lg hover:bg-indigo-50 transition-colors"
          >
            {expanded ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
            {expanded ? 'Hide Details' : 'Chart & Audit'}
          </button>
          <button
            onClick={() => onAskWhy(creator.creator_id, !creator.selected)}
            className="inline-flex items-center gap-1 text-xs font-semibold text-slate-600 hover:text-slate-900 px-2.5 py-1.5 rounded-lg hover:bg-slate-100 transition-colors"
          >
            <HelpCircle className="w-3.5 h-3.5" />
            Ask AI Why
          </button>
        </div>

        {creator.selected ? (
          <button
            disabled={disabled}
            onClick={() => onExclude(creator.creator_id)}
            className="inline-flex items-center gap-1 text-xs font-semibold text-rose-600 hover:bg-rose-50 border border-rose-200 px-3 py-1.5 rounded-lg transition-colors disabled:opacity-50"
          >
            <Trash2 className="w-3.5 h-3.5" />
            Remove
          </button>
        ) : (
          <button
            disabled={disabled}
            onClick={() => onInclude(creator.creator_id)}
            className="inline-flex items-center gap-1 text-xs font-semibold text-emerald-700 hover:bg-emerald-50 border border-emerald-200 px-3 py-1.5 rounded-lg transition-colors disabled:opacity-50"
          >
            <Plus className="w-3.5 h-3.5" />
            Pin / Add
          </button>
        )}
      </div>

      {/* Expandable Chart & Audit Evidence */}
      {expanded && (
        <div className="mt-4 pt-4 border-t border-slate-100 space-y-4">
          <div>
            <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500 mb-2">
              Recent Observed Posts vs. ML Forecast
            </div>
            <div className="h-40">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="label" tick={{ fontSize: 10, fill: '#64748b' }} />
                  <YAxis
                    tickFormatter={(v) => formatCompact(Number(v))}
                    tick={{ fontSize: 10, fill: '#64748b' }}
                    width={46}
                  />
                  <Tooltip formatter={(val: number) => [formatCompact(val), 'Views']} />
                  <Bar dataKey="views" radius={[6, 6, 0, 0]}>
                    {chartData.map((entry, idx) => (
                      <Cell key={idx} fill={entry.isPred ? '#4f46e5' : '#94a3b8'} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div>
            <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500 mb-2">
              Campaign Auditor Evidence (Indicators Only — Not Proof of Fraud)
            </div>
            <div className="space-y-1.5">
              {creator.audit_evidence.map((ev, idx) => (
                <div
                  key={idx}
                  className={`rounded-lg px-3 py-2 text-xs border ${
                    ev.severity === 'high'
                      ? 'bg-rose-50 border-rose-200 text-rose-900'
                      : ev.severity === 'warning'
                        ? 'bg-amber-50 border-amber-200 text-amber-900'
                        : 'bg-slate-50 border-slate-200 text-slate-700'
                  }`}
                >
                  <div className="flex items-center justify-between gap-2 font-semibold">
                    <span>{ev.flag}</span>
                    <span>{ev.metric_value}</span>
                  </div>
                  <p className="mt-0.5 text-[11px] opacity-90">{ev.detail}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
