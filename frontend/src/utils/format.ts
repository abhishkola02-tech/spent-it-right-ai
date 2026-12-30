export function formatINR(value: number): string {
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 0,
  }).format(Math.round(value || 0))
}

export function formatINRLakhs(value: number): string {
  if (Math.abs(value) >= 10_000_000) {
    return `₹${(value / 10_000_000).toFixed(2)} Cr`
  }
  if (Math.abs(value) >= 100_000) {
    const l = value / 100_000
    return `₹${Number.isInteger(l) ? l : l.toFixed(1)}L`
  }
  return formatINR(value)
}

export function formatCompact(value: number): string {
  if (Math.abs(value) >= 1_000_000) return `${(value / 1_000_000).toFixed(2)}M`
  if (Math.abs(value) >= 1_000) return `${(value / 1_000).toFixed(1)}K`
  return Math.round(value).toLocaleString('en-IN')
}

export function formatPct(rate: number, digits = 2): string {
  return `${(rate * 100).toFixed(digits)}%`
}

export const STRATEGY_LABELS: Record<string, { label: string; desc: string }> = {
  balanced: {
    label: 'Balanced',
    desc: 'Weighs predicted views, engagement, trend relevance, and audit trust evenly.',
  },
  max_reach: {
    label: 'Max Reach',
    desc: 'Prioritizes highest predicted views within budget while still blocking flagged creators.',
  },
  max_engagement: {
    label: 'Max Engagement',
    desc: 'Targets high engagement rates and authentic audience interaction over raw reach.',
  },
  low_risk: {
    label: 'Low Risk Only',
    desc: 'Restricts allocation strictly to Low Risk audited creators.',
  },
  affordable: {
    label: 'Affordable Mix',
    desc: 'Maximizes value per rupee across more cost-efficient creators.',
  },
}
