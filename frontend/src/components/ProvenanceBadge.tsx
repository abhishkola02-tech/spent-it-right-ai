import type { DataProvenance } from '../types'

const STYLES: Record<DataProvenance, { bg: string; text: string; label: string }> = {
  observed: {
    bg: 'bg-sky-50 border-sky-200',
    text: 'text-sky-700',
    label: 'Observed',
  },
  predicted: {
    bg: 'bg-indigo-50 border-indigo-200',
    text: 'text-indigo-700',
    label: 'ML Predicted',
  },
  simulated: {
    bg: 'bg-amber-50 border-amber-200',
    text: 'text-amber-700',
    label: 'Simulated',
  },
  estimated: {
    bg: 'bg-emerald-50 border-emerald-200',
    text: 'text-emerald-700',
    label: 'Estimated',
  },
  'observed+forecast': {
    bg: 'bg-violet-50 border-violet-200',
    text: 'text-violet-700',
    label: 'Observed + Forecast',
  },
}

export function ProvenanceBadge({
  type,
  label,
}: {
  type: DataProvenance
  label?: string
}) {
  const s = STYLES[type] || STYLES.estimated
  return (
    <span
      className={`inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-semibold uppercase tracking-wide border ${s.bg} ${s.text}`}
    >
      {label || s.label}
    </span>
  )
}
