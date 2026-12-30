import { useState } from 'react'
import { Sparkles, X } from 'lucide-react'
import type { StrategyType } from '../types'
import { STRATEGY_LABELS } from '../utils/format'

interface Props {
  open: boolean
  onClose: () => void
  onSubmit: (payload: { raw_prompt: string; budget_inr?: number; strategy: StrategyType }) => void
  isLoading: boolean
}

const PRESET_PROMPTS = [
  {
    label: 'Sunscreen · College · ₹10L',
    prompt: 'We are launching a sunscreen brand for college students with a budget of 10 lakhs.',
    budget: 1_000_000,
    strategy: 'balanced' as StrategyType,
  },
  {
    label: 'Sunscreen · Lean · ₹6L',
    prompt: 'Launch an affordable daily SPF sunscreen for college students in summer with a 6 lakh budget and strong engagement.',
    budget: 600_000,
    strategy: 'affordable' as StrategyType,
  },
  {
    label: 'Tech Earbuds · Gen-Z · ₹12L',
    prompt: 'Launching wireless earbuds for college students and gamers with a budget of 12 lakhs focused on maximum reach.',
    budget: 1_200_000,
    strategy: 'max_reach' as StrategyType,
  },
]

export function CreateCampaignModal({ open, onClose, onSubmit, isLoading }: Props) {
  const [prompt, setPrompt] = useState(PRESET_PROMPTS[0].prompt)
  const [budget, setBudget] = useState<string>('1000000')
  const [strategy, setStrategy] = useState<StrategyType>('balanced')

  if (!open) return null

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    const numBudget = Number(budget.replace(/[^0-9]/g, ''))
    onSubmit({
      raw_prompt: prompt.trim(),
      budget_inr: numBudget >= 50_000 ? numBudget : undefined,
      strategy,
    })
  }

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/50 backdrop-blur-sm flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl shadow-2xl border border-slate-200 max-w-xl w-full overflow-hidden">
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-100">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg bg-indigo-100 text-indigo-600 flex items-center justify-center">
              <Sparkles className="w-4 h-4" />
            </div>
            <div>
              <h2 className="text-base font-bold text-slate-900">Plan a New AI Campaign</h2>
              <p className="text-xs text-slate-500">All 3 agents execute live on real processed data.</p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg hover:bg-slate-100 text-slate-500"
            aria-label="Close modal"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="p-6 space-y-5">
          <div>
            <label className="text-xs font-semibold text-slate-600 uppercase tracking-wide">
              Quick Presets
            </label>
            <div className="mt-2 flex flex-wrap gap-2">
              {PRESET_PROMPTS.map((p) => (
                <button
                  type="button"
                  key={p.label}
                  onClick={() => {
                    setPrompt(p.prompt)
                    setBudget(String(p.budget))
                    setStrategy(p.strategy)
                  }}
                  className="text-xs font-medium px-3 py-1.5 rounded-full bg-slate-100 hover:bg-indigo-50 hover:text-indigo-700 text-slate-700 transition-colors"
                >
                  {p.label}
                </button>
              ))}
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 uppercase tracking-wide mb-1.5">
              Campaign Objective (Natural Language)
            </label>
            <textarea
              required
              rows={3}
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              placeholder="e.g., We are launching a sunscreen brand for college students with a budget of 10 lakhs."
              className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
            />
          </div>

          <div className="grid sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 uppercase tracking-wide mb-1.5">
                Total Budget (INR)
              </label>
              <input
                type="number"
                min={50000}
                max={50000000}
                step={25000}
                value={budget}
                onChange={(e) => setBudget(e.target.value)}
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm font-semibold focus:outline-none focus:ring-2 focus:ring-indigo-500"
              />
              <div className="mt-1.5 flex gap-1.5">
                {[600000, 1000000, 1500000].map((v) => (
                  <button
                    type="button"
                    key={v}
                    onClick={() => setBudget(String(v))}
                    className="text-[11px] font-medium px-2 py-0.5 rounded bg-slate-100 hover:bg-slate-200 text-slate-700"
                  >
                    ₹{v / 100000}L
                  </button>
                ))}
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 uppercase tracking-wide mb-1.5">
                Optimization Strategy
              </label>
              <select
                value={strategy}
                onChange={(e) => setStrategy(e.target.value as StrategyType)}
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm font-medium bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500"
              >
                {Object.entries(STRATEGY_LABELS).map(([k, v]) => (
                  <option key={k} value={k}>
                    {v.label}
                  </option>
                ))}
              </select>
              <p className="mt-1.5 text-[11px] text-slate-500">
                {STRATEGY_LABELS[strategy]?.desc}
              </p>
            </div>
          </div>

          <div className="flex items-center justify-end gap-2 pt-2 border-t border-slate-100">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2.5 rounded-xl text-sm font-semibold text-slate-600 hover:bg-slate-100"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={isLoading || prompt.trim().length < 3}
              className="px-5 py-2.5 rounded-xl text-sm font-semibold bg-indigo-600 hover:bg-indigo-700 text-white shadow-sm disabled:opacity-60"
            >
              {isLoading ? 'Generating Campaign Plan...' : 'Generate AI Campaign Plan'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
