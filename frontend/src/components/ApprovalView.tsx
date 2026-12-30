import { useState } from 'react'
import { CheckCircle2, Download, Printer, ShieldCheck, Unlock } from 'lucide-react'
import type { CampaignPlan } from '../types'
import { formatCompact, formatINR, formatPct } from '../utils/format'
import { ProvenanceBadge } from './ProvenanceBadge'

interface Props {
  campaign: CampaignPlan
  onApprove: (payload: {
    approved_by: string
    notes: string
    acknowledged_disclaimers: boolean
  }) => void
  onReopen: () => void
  isLoading: boolean
}

export function ApprovalView({ campaign, onApprove, onReopen, isLoading }: Props) {
  const [approver, setApprover] = useState(campaign.approved_by || 'Brand Manager')
  const [notes, setNotes] = useState(campaign.approval_notes || '')
  const [ack, setAck] = useState(campaign.status === 'approved')

  const downloadJson = () => {
    const blob = new Blob([JSON.stringify(campaign, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `spend-it-right-${campaign.id}.json`
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <div className="space-y-5 max-w-4xl mx-auto">
      <div className="card-surface p-6">
        <div className="flex flex-wrap items-start justify-between gap-4 border-b border-slate-100 pb-4">
          <div>
            <div className="flex items-center gap-2">
              <span
                className={`inline-flex items-center gap-1 text-xs font-bold px-2.5 py-1 rounded-full ${
                  campaign.status === 'approved'
                    ? 'bg-emerald-100 text-emerald-800'
                    : 'bg-amber-100 text-amber-800'
                }`}
              >
                <CheckCircle2 className="w-3.5 h-3.5" />
                {campaign.status === 'approved' ? 'Approved & Locked' : 'Pending Approval'}
              </span>
              <span className="text-xs text-slate-500">ID: {campaign.id}</span>
            </div>
            <h2 className="mt-2 text-xl font-extrabold text-slate-900">
              {campaign.brief.product} — Final Campaign Brief
            </h2>
            <p className="text-sm text-slate-600">Target: {campaign.brief.audience}</p>
          </div>

          <div className="flex gap-2 no-print">
            <button
              onClick={downloadJson}
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl border border-slate-300 bg-white hover:bg-slate-50 text-xs font-semibold text-slate-700"
            >
              <Download className="w-3.5 h-3.5" /> Export JSON
            </button>
            <button
              onClick={() => window.print()}
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl border border-slate-300 bg-white hover:bg-slate-50 text-xs font-semibold text-slate-700"
            >
              <Printer className="w-3.5 h-3.5" /> Print Brief
            </button>
          </div>
        </div>

        {/* Summary Metrics */}
        <div className="mt-5 grid grid-cols-2 sm:grid-cols-4 gap-3">
          <div className="rounded-xl bg-slate-50 p-3">
            <div className="text-[10px] font-semibold uppercase text-slate-500">Total Budget</div>
            <div className="mt-1 text-base font-extrabold text-slate-900">
              {formatINR(campaign.metrics.total_budget_inr)}
            </div>
          </div>
          <div className="rounded-xl bg-indigo-50 p-3">
            <div className="text-[10px] font-semibold uppercase text-indigo-700">Allocated Spend</div>
            <div className="mt-1 text-base font-extrabold text-indigo-900">
              {formatINR(campaign.metrics.allocated_budget_inr)}
            </div>
          </div>
          <div className="rounded-xl bg-slate-50 p-3">
            <div className="text-[10px] font-semibold uppercase text-slate-500">Expected Views</div>
            <div className="mt-1 text-base font-extrabold text-slate-900">
              {formatCompact(campaign.metrics.predicted_views_expected)}
            </div>
          </div>
          <div className="rounded-xl bg-emerald-50 p-3">
            <div className="text-[10px] font-semibold uppercase text-emerald-700">Engagements</div>
            <div className="mt-1 text-base font-extrabold text-emerald-900">
              {formatCompact(campaign.metrics.predicted_engagements)}
            </div>
          </div>
        </div>

        {/* Executive Rationale */}
        <div className="mt-5 rounded-xl bg-slate-50 border border-slate-200/80 p-4 text-xs text-slate-700 leading-relaxed">
          <div className="font-bold text-slate-900 mb-1">Executive AI Recommendation</div>
          {campaign.executive_explanation}
        </div>

        {/* Creator Allocation Table */}
        <div className="mt-5 overflow-x-auto">
          <table className="w-full text-xs border-collapse">
            <thead>
              <tr className="border-b border-slate-200 text-left text-[10px] uppercase tracking-wide text-slate-500">
                <th className="py-2 pr-3">Creator (Anonymized)</th>
                <th className="py-2 px-2">Category</th>
                <th className="py-2 px-2">Sim. Fee</th>
                <th className="py-2 px-2">Pred. Views (80% Range)</th>
                <th className="py-2 px-2">Pred. ER</th>
                <th className="py-2 px-2">Audit Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {campaign.recommendations.map((c) => (
                <tr key={c.creator_id}>
                  <td className="py-2.5 pr-3 font-bold text-slate-900">{c.creator_id}</td>
                  <td className="py-2.5 px-2 text-slate-600">{c.category}</td>
                  <td className="py-2.5 px-2 font-semibold">{formatINR(c.allocated_budget_inr)}</td>
                  <td className="py-2.5 px-2">
                    <strong>{formatCompact(c.predicted_views.expected)}</strong>{' '}
                    <span className="text-slate-500">
                      ({formatCompact(c.predicted_views.low)}–{formatCompact(c.predicted_views.high)})
                    </span>
                  </td>
                  <td className="py-2.5 px-2">{formatPct(c.predicted_engagement_rate)}</td>
                  <td className="py-2.5 px-2">
                    <span
                      className={`text-[10px] font-semibold px-2 py-0.5 rounded-full ${
                        c.audit_status === 'Low Risk'
                          ? 'bg-emerald-100 text-emerald-700'
                          : 'bg-amber-100 text-amber-700'
                      }`}
                    >
                      {c.audit_status} ({c.audit_score.toFixed(0)})
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* Data Provenance Legend */}
        <div className="mt-5 pt-4 border-t border-slate-100">
          <div className="text-[10px] font-bold uppercase tracking-wide text-slate-500 mb-2">
            Data Transparency & Provenance Summary
          </div>
          <div className="grid sm:grid-cols-2 gap-2 text-[11px] text-slate-600">
            <div className="flex items-start gap-2">
              <ProvenanceBadge type="observed" />
              <span>{campaign.provenance_legend.observed}</span>
            </div>
            <div className="flex items-start gap-2">
              <ProvenanceBadge type="predicted" />
              <span>{campaign.provenance_legend.predicted}</span>
            </div>
            <div className="flex items-start gap-2">
              <ProvenanceBadge type="simulated" />
              <span>{campaign.provenance_legend.simulated}</span>
            </div>
            <div className="flex items-start gap-2">
              <ProvenanceBadge type="estimated" />
              <span>{campaign.provenance_legend.estimated}</span>
            </div>
          </div>
        </div>

        {/* Approval Form */}
        <div className="mt-6 pt-5 border-t border-slate-200 no-print">
          {campaign.status === 'approved' ? (
            <div className="rounded-xl bg-emerald-50 border border-emerald-200 p-4 flex flex-wrap items-center justify-between gap-3 text-emerald-900">
              <div className="flex items-center gap-3">
                <ShieldCheck className="w-6 h-6 text-emerald-600 shrink-0" />
                <div className="text-xs">
                  <div className="font-bold">
                    Campaign Approved by {campaign.approved_by}
                  </div>
                  <div className="opacity-80 mt-0.5">
                    Timestamp: {campaign.approved_at ? new Date(campaign.approved_at).toLocaleString() : '—'}
                    {campaign.approval_notes ? ` · Notes: ${campaign.approval_notes}` : ''}
                  </div>
                </div>
              </div>
              <button
                onClick={onReopen}
                disabled={isLoading}
                className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl bg-white hover:bg-emerald-100 border border-emerald-300 text-emerald-900 text-xs font-semibold disabled:opacity-50"
              >
                <Unlock className="w-3.5 h-3.5" /> Reopen Draft
              </button>
            </div>
          ) : (
            <div className="space-y-3">
              <div className="grid sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-[11px] font-semibold text-slate-700 mb-1">
                    Approver Name / Role
                  </label>
                  <input
                    value={approver}
                    onChange={(e) => setApprover(e.target.value)}
                    className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs font-medium"
                  />
                </div>
                <div>
                  <label className="block text-[11px] font-semibold text-slate-700 mb-1">
                    Approval Notes (optional)
                  </label>
                  <input
                    value={notes}
                    onChange={(e) => setNotes(e.target.value)}
                    placeholder="e.g., Ready for creator outreach after manual audit check"
                    className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs"
                  />
                </div>
              </div>

              <label className="flex items-start gap-2 text-xs text-slate-700 cursor-pointer">
                <input
                  type="checkbox"
                  checked={ack}
                  onChange={(e) => setAck(e.target.checked)}
                  className="mt-0.5 rounded border-slate-300 text-indigo-600"
                />
                <span>
                  I understand that creator fees & audience scale proxies are simulated for planning,
                  ML forecasts include 80% uncertainty intervals, and audit flags are review indicators — not proof of fraud.
                </span>
              </label>

              <button
                disabled={!ack || isLoading}
                onClick={() =>
                  onApprove({
                    approved_by: approver,
                    notes,
                    acknowledged_disclaimers: ack,
                  })
                }
                className="px-6 py-3 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-sm font-bold shadow-sm disabled:opacity-50"
              >
                {isLoading ? 'Approving...' : 'Approve & Lock Campaign Plan'}
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
