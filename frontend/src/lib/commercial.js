/** DEV-07b: shared Commercial labels, helpers and formatters. */
import { can } from './permissions'
import { faNum, formatJalali } from './format'

export const PROPOSAL_STATUS_LABELS = {
  draft: 'پیش‌نویس',
  submitted: 'ارسال‌شده',
  accepted: 'پذیرفته‌شده',
  rejected: 'ردشده',
  cancelled: 'لغوشده',
}

export const PROPOSAL_STATUS_STYLES = {
  draft: 'bg-slate-100 text-slate-700 dark:bg-slate-700 dark:text-slate-200',
  submitted: 'bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-200',
  accepted: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-200',
  rejected: 'bg-red-100 text-red-800 dark:bg-red-900/40 dark:text-red-200',
  cancelled: 'bg-slate-100 text-slate-500 dark:bg-slate-800 dark:text-slate-400',
}

export const VERSION_STATUS_LABELS = {
  draft: 'پیش‌نویس',
  submitted: 'در انتظار تصمیم',
  accepted: 'پذیرفته‌شده',
  rejected: 'ردشده',
}

export const VERSION_STATUS_STYLES = {
  draft: 'bg-slate-100 text-slate-700 dark:bg-slate-700 dark:text-slate-200',
  submitted: 'bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-200',
  accepted: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-200',
  rejected: 'bg-red-100 text-red-800 dark:bg-red-900/40 dark:text-red-200',
}

export const CONTRACT_STATUS_LABELS = {
  draft: 'پیش‌نویس',
  active: 'فعال',
  signed: 'امضاشده',
  closed: 'بسته‌شده',
  cancelled: 'لغوشده',
}

export const CONTRACT_STATUS_STYLES = {
  draft: 'bg-slate-100 text-slate-700 dark:bg-slate-700 dark:text-slate-200',
  active: 'bg-sky-100 text-sky-800 dark:bg-sky-900/40 dark:text-sky-200',
  signed: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-200',
  closed: 'bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300',
  cancelled: 'bg-red-100 text-red-800 dark:bg-red-900/40 dark:text-red-200',
}

export const APPROVAL_DECISION_LABELS = {
  approved: 'تأییدشده',
  rejected: 'ردشده',
}

export const APPROVAL_DECISION_STYLES = {
  approved: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-200',
  rejected: 'bg-red-100 text-red-800 dark:bg-red-900/40 dark:text-red-200',
}

export const CURRENCY_LABELS = {
  IRT: 'ریال',
  USD: 'دلار',
  EUR: 'یورو',
}

export const CURRENCY_OPTIONS = ['IRT', 'USD', 'EUR']

export const ANCHOR_LABELS = {
  inquiry: 'درخواست',
  lead: 'سرنخ',
  project: 'پروژه',
}

export const ANCHOR_FIELDS = ['inquiry', 'lead', 'project']

export function canWriteCommercial(user) {
  if (!user) return false
  if (user.is_superuser) return true
  return can(user, 'can_manage_commercial')
}

export function canReadCommercial(user) {
  if (!user) return false
  if (user.is_superuser) return true
  if (canWriteCommercial(user)) return true
  return user.role_code === 'accountant'
}

export function flattenErrors(error, fallback = 'خطا در ارتباط با سرور. لطفاً دوباره تلاش کنید.') {
  const data = error?.response?.data
  if (!data) return fallback
  if (typeof data === 'string') return data
  if (Array.isArray(data)) return data.join(' ')
  if (data.detail) return String(data.detail)
  return Object.entries(data)
    .map(([, value]) => {
      const text = Array.isArray(value)
        ? value.join(' ')
        : value && typeof value === 'object'
          ? Object.values(value).flat().join(' ')
          : String(value)
      return text
    })
    .filter(Boolean)
    .join(' | ') || fallback
}

export function toList(data) {
  if (Array.isArray(data)) return data
  return data?.results || []
}

export function formatNumber(value, digits = 2) {
  if (value === null || value === undefined || value === '' || Number.isNaN(Number(value))) return '—'
  return Number(value).toLocaleString('fa-IR', { maximumFractionDigits: digits })
}

export function formatDate(value) {
  if (!value) return '—'
  return formatJalali(value)
}

export function currencyLabel(code, display) {
  if (display) return display
  return CURRENCY_LABELS[code] || code || ''
}

export function formatMoneyValue(value, currency, display) {
  const amount = formatNumber(value)
  if (amount === '—') return amount
  const label = currencyLabel(currency, display)
  return label ? `${amount} ${label}` : amount
}

export function proposalCode(proposal) {
  if (!proposal) return ''
  return `PROP-${proposal.id}`
}

export function proposalTitle(proposal) {
  if (!proposal) return ''
  const current = proposal.current_version_detail
  if (current?.title) return current.title
  const versions = Array.isArray(proposal.versions) ? proposal.versions : []
  const titled = [...versions].sort((a, b) => (b.version_no || 0) - (a.version_no || 0))
    .find((version) => version?.title)
  return titled?.title || `پیشنهاد ${faNum(proposal.id)}`
}

export function anchorText(proposal, field) {
  if (!proposal) return ''
  const label = proposal[`${field}_label`]
  if (label) return label
  const id = proposal[field]
  return id ? `#${id}` : ''
}

export function anchorSummary(proposal) {
  if (!proposal) return []
  const result = []
  for (const field of ANCHOR_FIELDS) {
    if (proposal[field]) {
      result.push({
        field,
        label: ANCHOR_LABELS[field],
        text: anchorText(proposal, field),
      })
    }
  }
  return result
}

/** Link target for a proposal anchor (null when no safe UI route exists). */
export function anchorLink(proposal, field) {
  if (!proposal) return null
  const id = proposal[field]
  if (!id) return null
  if (field === 'inquiry') return `/inquiries/${id}`
  if (field === 'lead') return `/leads/${id}`
  if (field === 'project') {
    const label = proposal.project_label || ''
    const code = label.includes(' — ') ? label.split(' — ')[0] : ''
    return code ? `/projects/${encodeURIComponent(code)}` : '/projects'
  }
  return null
}

const KNOWN_LINE_FIELDS = [
  'description', 'title', 'name', 'item',
  'quantity', 'qty',
  'unit_price', 'unitPrice', 'price',
  'total', 'amount',
]

/** Normalize heterogeneous line_items JSON into display rows. */
export function normalizeLineItems(items) {
  if (!Array.isArray(items)) return []
  return items
    .filter((item) => item && typeof item === 'object' && !Array.isArray(item))
    .map((item, index) => {
      const description = item.description ?? item.title ?? item.name ?? item.item ?? ''
      const quantity = item.quantity ?? item.qty ?? ''
      const unitPrice = item.unit_price ?? item.unitPrice ?? item.price ?? ''
      const total = item.total ?? item.amount ?? ''
      const extras = Object.entries(item).filter(([key]) => !KNOWN_LINE_FIELDS.includes(key))
      return {
        key: String(index),
        description: description === '' ? JSON.stringify(item) : String(description),
        quantity,
        unit_price: unitPrice,
        total,
        extras,
      }
    })
}

export function numericValue(value) {
  if (value === null || value === undefined || value === '') return null
  const parsed = Number(value)
  return Number.isFinite(parsed) ? parsed : null
}

export function sumLineItemTotals(rows, field = 'total') {
  if (!Array.isArray(rows)) return 0
  return rows.reduce((sum, row) => sum + (numericValue(row?.[field]) || 0), 0)
}

export function blankLineItem() {
  return { description: '', quantity: '1', unit_price: '', total: '' }
}

/** Build a clean line_items payload from editable rows. */
export function rowsToLineItems(rows) {
  if (!Array.isArray(rows)) return []
  return rows
    .map((row) => {
      const description = String(row?.description || '').trim()
      const quantity = numericValue(row?.quantity)
      const unitPrice = numericValue(row?.unit_price)
      const total = numericValue(row?.total)
      if (!description && quantity === null && unitPrice === null && total === null) return null
      const item = { description: description || 'قلم' }
      if (quantity !== null) item.quantity = quantity
      if (unitPrice !== null) item.unit_price = unitPrice
      if (total !== null) item.total = total
      return item
    })
    .filter(Boolean)
}

export function lineItemsToRows(items) {
  const normalized = normalizeLineItems(items)
  if (!normalized.length) return [blankLineItem()]
  return normalized.map((row) => ({
    description: row.description,
    quantity: row.quantity === '' ? '' : String(row.quantity),
    unit_price: row.unit_price === '' ? '' : String(row.unit_price),
    total: row.total === '' ? '' : String(row.total),
  }))
}

export function memberLabel(member) {
  if (!member) return '—'
  return member.full_name || member.email || `کاربر ${faNum(member.id)}`
}

export function versionLabel(version) {
  if (!version) return '—'
  return `نسخه ${faNum(version.version_no)}`
}
