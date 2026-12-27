const standard = new Intl.NumberFormat('en', { maximumSignificantDigits: 4 })
const integer = new Intl.NumberFormat('en')
const scientific = new Intl.NumberFormat('en', {
  notation: 'scientific',
  maximumSignificantDigits: 3,
})

export function formatNumber(v: number | null | undefined, unit?: string | null): string {
  if (v == null) return '–'
  const text = Number.isInteger(v)
    ? integer.format(v)
    : Math.abs(v) < 0.001
      ? scientific.format(v)
      : standard.format(v)
  return unit ? `${text} ${unit}` : text
}

const clock = new Intl.DateTimeFormat('en-GB', { dateStyle: 'short', timeStyle: 'medium' })
export const formatDate = (iso: string | null | undefined) =>
  iso ? clock.format(new Date(iso)) : '–'

export function formatDuration(start?: string | null, end?: string | null): string {
  if (!start || !end) return '–'
  return `${formatNumber((Date.parse(end) - Date.parse(start)) / 1000)} s`
}

/** "rate_surah_50" → "Rate surah 50" */
export function label(name: string): string {
  if (name === 'p_value') return 'p-value'
  const text = name.replaceAll('_', ' ')
  return text.charAt(0).toUpperCase() + text.slice(1)
}

/** Parameters of a run, without the convention, which is shown separately. */
export function describeParameters(parameters: Record<string, unknown>): string {
  return Object.entries(parameters)
    .filter(([name]) => name !== 'convention')
    .map(([name, v]) => `${label(name)}: ${v}`)
    .join(' · ')
}

export const STATUSES = { proposed: 'Proposed', kept: 'Kept', rejected: 'Rejected' }
