import {
  AlertTriangle,
  BarChart3,
  CheckCircle2,
  ShieldAlert,
  ShieldCheck,
  TrendingUp,
} from 'lucide-react'
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import type { AgentConflict, AgentStatusSummary, TrendTopic } from '../types'
import { formatCompact } from '../utils/format'
import { ProvenanceBadge } from './ProvenanceBadge'

interface Props {
  agents: AgentStatusSummary[]
  conflicts: AgentConflict[]
  trends: TrendTopic[]
}

const ICONS = {
  trend_scout: { Icon: TrendingUp, bg: 'bg-violet-100', text: 'text-violet-700' },
  influencer_intel: { Icon: BarChart3, bg: 'bg-indigo-100', text: 'text-indigo-700' },
  campaign_auditor: { Icon: ShieldCheck, bg: 'bg-emerald-100', text: 'text-emerald-700' },
}

export function AgentsPanel({ agents, conflicts, trends }: Props) {
  const topTrend = trends[0]

  return (
    <div className="space-y-5">
      {/* Three Agent Cards */}
      <div className="grid md:grid-cols-3 gap-4">
        {agents.map((ag) => {
          const visual = ICONS[ag.agent_id]
          const Icon = visual.Icon
          const isWarn = ag.status === 'warning'
          return (
            <div key={ag.agent_id} className="card-surface p-5 flex flex-col">
              <div className="flex items-start justify-between gap-2">
                <div className="flex items-center gap-2.5">
                  <div className={`w-9 h-9 rounded-xl flex items-center justify-center ${visual.bg} ${visual.text}`}>
                    <Icon className="w-4.5 h-4.5" />
                  </div>
                  <div>
                    <h3 className="text-sm font-bold text-slate-900">{ag.agent_name}</h3>
                    <div className="flex items-center gap-1 text-[11px] font-medium">
                      {isWarn ? (
                        <span className="inline-flex items-center gap-1 text-amber-600">
                          <ShieldAlert className="w-3 h-3" /> Completed with warnings
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 text-emerald-600">
                          <CheckCircle2 className="w-3 h-3" /> Active & verified
                        </span>
                      )}
                    </div>
                  </div>
                </div>
                <ProvenanceBadge type={ag.provenance as 'observed' | 'predicted' | 'estimated' | 'observed+forecast'} />
              </div>

              <div className="mt-3 text-sm font-semibold text-slate-800">{ag.headline}</div>
              <p className="mt-1.5 text-xs text-slate-600 leading-relaxed flex-1">{ag.details}</p>

              <div className="mt-4 pt-3 border-t border-slate-100 grid grid-cols-2 gap-2">
                {Object.entries(ag.key_metrics)
                  .slice(0, 4)
                  .map(([k, v]) => (
                    <div key={k} className="bg-slate-50 rounded-lg px-2.5 py-1.5">
                      <div className="text-[10px] text-slate-500 uppercase truncate">
                        {k.replace(/_/g, ' ')}
                      </div>
                      <div className="text-xs font-bold text-slate-800 truncate">{String(v)}</div>
                    </div>
                  ))}
              </div>
            </div>
          )
        })}
      </div>

      {/* Multi-Agent Disagreement Resolution */}
      {conflicts.length > 0 && (
        <div className="rounded-2xl border border-amber-200 bg-amber-50/70 p-4 sm:p-5">
          <div className="flex items-center gap-2 text-amber-900 font-bold text-sm">
            <AlertTriangle className="w-4 h-4 text-amber-600" />
            Multi-Agent Conflicts Detected & Resolved ({conflicts.length})
          </div>
          <p className="mt-1 text-xs text-amber-800/80">
            When agents disagree (e.g., high predicted reach vs. unusual engagement patterns), Spend It Right AI explicitly surfaces the conflict and adjusts creator priority instead of hiding it.
          </p>
          <div className="mt-3 grid md:grid-cols-2 gap-2.5">
            {conflicts.slice(0, 6).map((c, idx) => (
              <div key={`${c.creator_id}-${idx}`} className="bg-white rounded-xl border border-amber-200/80 p-3">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-bold text-slate-900">{c.creator_id}</span>
                  <span className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-amber-100 text-amber-800">
                    {c.agents_involved.join(' vs ')}
                  </span>
                </div>
                <p className="mt-1 text-xs text-slate-700">{c.issue}</p>
                <p className="mt-1 text-[11px] font-medium text-emerald-700">
                  Resolution: {c.resolution}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Trend Scout Real Time-Series Panel */}
      <div className="grid lg:grid-cols-5 gap-4">
        <div className="lg:col-span-3 card-surface p-5">
          <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
            <div>
              <h3 className="text-sm font-bold text-slate-900">
                Trend Scout Forecast — {topTrend?.category || 'Top Category'}
              </h3>
              <p className="text-xs text-slate-500">
                Observed monthly average views with 1-period OLS linear trend forecast
              </p>
            </div>
            <ProvenanceBadge type="observed+forecast" />
          </div>
          {topTrend && topTrend.series.length > 0 ? (
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={topTrend.series} margin={{ top: 8, right: 12, left: 0, bottom: 0 }}>
                  <defs>
                    <linearGradient id="trendGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#6366f1" stopOpacity={0.28} />
                      <stop offset="95%" stopColor="#6366f1" stopOpacity={0.02} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="month" tick={{ fontSize: 11, fill: '#64748b' }} />
                  <YAxis
                    tickFormatter={(v) => formatCompact(Number(v))}
                    tick={{ fontSize: 11, fill: '#64748b' }}
                    width={52}
                  />
                  <Tooltip
                    formatter={(val: number) => [formatCompact(val), 'Avg Views']}
                    contentStyle={{
                      borderRadius: 12,
                      border: '1px solid #e2e8f0',
                      fontSize: 12,
                    }}
                  />
                  <Area
                    type="monotone"
                    dataKey="avg_views"
                    stroke="#4f46e5"
                    strokeWidth={2.5}
                    fill="url(#trendGrad)"
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="h-56 flex items-center justify-center text-sm text-slate-400">
              No trend series available.
            </div>
          )}
        </div>

        <div className="lg:col-span-2 card-surface p-5">
          <h3 className="text-sm font-bold text-slate-900 mb-3">Relevant Content Categories</h3>
          <div className="space-y-2.5 max-h-60 overflow-y-auto pr-1">
            {trends.slice(0, 6).map((t) => (
              <div key={t.category} className="p-2.5 rounded-xl bg-slate-50 border border-slate-100">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-bold text-slate-900">{t.category}</span>
                  <span
                    className={`text-[10px] font-semibold px-2 py-0.5 rounded-full ${
                      t.trend_status === 'Growing'
                        ? 'bg-emerald-100 text-emerald-700'
                        : t.trend_status === 'Declining'
                          ? 'bg-rose-100 text-rose-700'
                          : 'bg-slate-200 text-slate-700'
                    }`}
                  >
                    {t.trend_status} ({t.growth_rate_pct > 0 ? '+' : ''}
                    {t.growth_rate_pct}%/mo)
                  </span>
                </div>
                <div className="mt-1 flex items-center justify-between text-[11px] text-slate-500">
                  <span>{t.historical_post_count.toLocaleString()} observed posts</span>
                  <span className="font-semibold text-indigo-600">
                    Relevance: {t.campaign_relevance} ({t.relevance_score}%)
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}
