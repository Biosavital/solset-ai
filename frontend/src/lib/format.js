/** Persian-first formatting helpers (fa-IR, Jalali calendar, RTL friendly). */

export function faNum(value, fallback = '—') {
  if (value === null || value === undefined || value === '' || Number.isNaN(Number(value))) {
    return fallback
  }
  return Number(value).toLocaleString('fa-IR', { maximumFractionDigits: 1 })
}

export function faPercent(value, fallback = '—') {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return fallback
  return `${faNum(Math.round(Number(value)))}٪`
}

export function parseDate(value) {
  if (!value) return null
  if (value instanceof Date) return value
  const d = new Date(value)
  return Number.isNaN(d.getTime()) ? null : d
}

export function formatJalali(value, tz = 'Asia/Tehran', opts = {}) {
  const d = parseDate(value)
  if (!d) return opts.fallback ?? '—'
  try {
    return new Intl.DateTimeFormat('fa-IR-u-ca-persian', {
      timeZone: tz,
      year: opts.year ?? 'numeric',
      month: opts.month ?? 'short',
      day: opts.day ?? 'numeric',
      ...(opts.weekday ? { weekday: opts.weekday } : {}),
    }).format(d)
  } catch {
    return d.toLocaleDateString('fa-IR')
  }
}

export function formatTime(value, tz = 'Asia/Tehran', withSeconds = false) {
  const d = parseDate(value)
  if (!d) return '—'
  try {
    return new Intl.DateTimeFormat('fa-IR', {
      timeZone: tz,
      hour: '2-digit',
      minute: '2-digit',
      ...(withSeconds ? { second: '2-digit' } : {}),
      hour12: false,
    }).format(d)
  } catch {
    return d.toLocaleTimeString('fa-IR')
  }
}

export function formatDateTime(value, tz = 'Asia/Tehran') {
  const d = parseDate(value)
  if (!d) return '—'
  return `${formatJalali(d, tz)}، ${formatTime(d, tz)}`
}

export function dayLabel(value, tz = 'Asia/Tehran') {
  const d = parseDate(value)
  if (!d) return '—'
  const today = new Date()
  const fmt = (x) => formatJalali(x, tz)
  if (fmt(d) === fmt(today)) return 'امروز'
  const tomorrow = new Date(today.getTime() + 24 * 3600 * 1000)
  if (fmt(d) === fmt(tomorrow)) return 'فردا'
  return fmt(d)
}

export function isPast(value) {
  const d = parseDate(value)
  return !!d && d.getTime() < Date.now()
}

export function formatMoney(value, currency = 'IRR') {
  if (value === null || value === undefined || value === '') return '—'
  const labels = { IRR: 'ریال', IRT: 'تومان', USD: 'دلار', EUR: 'یورو' }
  return `${faNum(value)} ${labels[currency] || currency}`
}

export function initials(name) {
  const parts = String(name || '').trim().split(/\s+/).filter(Boolean)
  if (!parts.length) return '؟'
  return parts.slice(0, 2).map((p) => p[0]).join('')
}
