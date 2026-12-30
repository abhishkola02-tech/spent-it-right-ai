import {
  ArrowRight,
  BarChart3,
  CheckCircle2,
  ShieldCheck,
  Sparkles,
  TrendingUp,
  Wallet,
} from 'lucide-react'
import type { ModelMetricsReport } from '../types'
import { formatCompact } from '../utils/format'

interface Props {
  metrics: ModelMetricsReport | null
  onLaunchDemo: () => void
  onOpenCreate: () => void
  isLoading: boolean
}

export function LandingView({ metrics, onLaunchDemo, onOpenCreate, isLoading }: Props) {
  const bestModel = metrics?.best_model_name || 'Scikit-Learn Regressor'
  const coverage = metrics?.interval_calibration?.chosen_empirical_coverage_pct
  const testRows = metrics?.split?.test_rows
  const logR2 = metrics ? metrics.models[bestModel]?.log_r2 : undefined

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 py-10 sm:py-16">
      {/* Hero */}
      <div className="text-center max-w-3xl mx-auto">
        <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-indigo-50 border border-indigo-200/80 text-indigo-700 text-xs font-semibold mb-6">
          <Sparkles className="w-3.5 h-3.5" />
          Multi-Agent Campaign Planning & Real ML Forecasting
        </div>

        <h1 className="text-4xl sm:text-5xl font-extrabold tracking-tight text-slate-900 leading-[1.1]">
          Stop Guessing Influencer Spend.{' '}
          <span className="bg-gradient-to-r from-indigo-600 to-violet-600 bg-clip-text text-transparent">
            Spend It Right AI.
          </span>
        </h1>

        <p className="mt-5 text-base sm:text-lg text-slate-600 leading-relaxed">
          Describe your campaign goal and budget in plain English. Three specialized AI agents —{' '}
          <span className="font-semibold text-slate-800">Trend Scout</span>,{' '}
          <span className="font-semibold text-slate-800">Influencer Intel</span>, and{' '}
          <span className="font-semibold text-slate-800">Campaign Auditor</span> — collaborate to
          forecast views, flag risks, resolve conflicts, and optimize every rupee.
        </p>

        <div className="mt-8 flex flex-col sm:flex-row items-center justify-center gap-3">
          <button
            onClick={onLaunchDemo}
            disabled={isLoading}
            className="w-full sm:w-auto inline-flex items-center justify-center gap-2 px-6 py-3.5 rounded-xl bg-slate-900 hover:bg-indigo-600 text-white font-semibold text-sm shadow-lg shadow-slate-900/15 transition-all disabled:opacity-60"
          >
            {isLoading ? 'Running 3 AI Agents...' : 'Run Sunscreen ₹10L Demo'}
            <ArrowRight className="w-4 h-4" />
          </button>
          <button
            onClick={onOpenCreate}
            disabled={isLoading}
            className="w-full sm:w-auto inline-flex items-center justify-center gap-2 px-6 py-3.5 rounded-xl bg-white hover:bg-slate-50 border border-slate-300 text-slate-800 font-semibold text-sm transition-all disabled:opacity-60"
          >
            Create Custom Campaign
          </button>
        </div>

        {/* Live Real ML Verification Strip */}
        <div className="mt-10 grid grid-cols-2 sm:grid-cols-4 gap-3 text-left">
          <div className="card-surface p-4">
            <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
              Trained Model
            </div>
            <div className="mt-1 text-sm font-bold text-slate-900 truncate" title={bestModel}>
              {bestModel.replace(' Regressor', '')}
            </div>
            <div className="mt-0.5 text-[11px] text-indigo-600 font-medium">
              Chronological split
            </div>
          </div>
          <div className="card-surface p-4">
            <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
              Test Log-R²
            </div>
            <div className="mt-1 text-xl font-extrabold text-slate-900">
              {logR2 !== undefined ? logR2.toFixed(3) : '—'}
            </div>
            <div className="mt-0.5 text-[11px] text-slate-500">
              {testRows ? `${formatCompact(testRows)} unseen future posts` : 'Loading...'}
            </div>
          </div>
          <div className="card-surface p-4">
            <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
              80% Interval Coverage
            </div>
            <div className="mt-1 text-xl font-extrabold text-emerald-700">
              {coverage !== undefined ? `${coverage.toFixed(1)}%` : '—'}
            </div>
            <div className="mt-0.5 text-[11px] text-slate-500">
              Empirical test coverage
            </div>
          </div>
          <div className="card-surface p-4">
            <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
              Data Transparency
            </div>
            <div className="mt-1 text-sm font-bold text-slate-900">
              100% Traceable
            </div>
            <div className="mt-0.5 text-[11px] text-amber-600 font-medium">
              Observed vs Predicted vs Sim
            </div>
          </div>
        </div>
      </div>

      {/* Three Agents Overview */}
      <div className="mt-16 grid md:grid-cols-3 gap-5">
        {[
          {
            icon: TrendingUp,
            color: 'bg-violet-100 text-violet-700',
            title: 'Agent 1: Trend Scout',
            desc: 'Analyzes real observed historical category time-series to surface growing content formats and campaign relevance — zero invented trend stats.',
          },
          {
            icon: BarChart3,
            color: 'bg-indigo-100 text-indigo-700',
            title: 'Agent 2: Influencer Intel',
            desc: 'Predicts future post views and engagements with scikit-learn models trained strictly on past-only lag features, reporting low/expected/high intervals.',
          },
          {
            icon: ShieldCheck,
            color: 'bg-emerald-100 text-emerald-700',
            title: 'Agent 3: Campaign Auditor',
            desc: 'Screens creators using Isolation Forest outlier detection, z-scores, volatility checks, and brand-safety rules. Flags patterns for review — never accusations.',
          },
        ].map((card) => (
          <div key={card.title} className="card-surface p-6">
            <div className={`w-10 h-10 rounded-xl flex items-center justify-center ${card.color}`}>
              <card.icon className="w-5 h-5" />
            </div>
            <h3 className="mt-4 text-base font-bold text-slate-900">{card.title}</h3>
            <p className="mt-2 text-sm text-slate-600 leading-relaxed">{card.desc}</p>
          </div>
        ))}
      </div>

      {/* Why it beats spreadsheets */}
      <div className="mt-10 card-surface p-6 sm:p-8 flex flex-col md:flex-row items-start md:items-center justify-between gap-6 bg-gradient-to-br from-slate-900 to-indigo-950 text-white border-0">
        <div>
          <div className="inline-flex items-center gap-1.5 text-indigo-300 text-xs font-semibold uppercase tracking-wider">
            <Wallet className="w-4 h-4" />
            AI-Native Copilot Workflow
          </div>
          <h2 className="mt-2 text-2xl font-bold">
            Don't just read a dashboard. Reshape the plan in plain English.
          </h2>
          <div className="mt-3 flex flex-wrap gap-x-5 gap-y-2 text-sm text-slate-300">
            {[
              '"Reduce my budget to 6 lakhs"',
              '"Remove Creator_003"',
              '"Find creators with better engagement"',
              '"Compare with a 6L plan"',
            ].map((q) => (
              <span key={q} className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
                {q}
              </span>
            ))}
          </div>
        </div>
        <button
          onClick={onLaunchDemo}
          disabled={isLoading}
          className="shrink-0 px-5 py-3 rounded-xl bg-white text-slate-900 hover:bg-indigo-50 font-semibold text-sm transition-all"
        >
          Launch Workspace
        </button>
      </div>
    </div>
  )
}
