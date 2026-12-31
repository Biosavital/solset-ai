/** DEV-07a: shared Engineering labels and helpers. */
import api from '../api/client'
import { canAny } from './permissions'
import { faNum, formatJalali } from './format'

export const APPROVER_ROLE_CODES = ['CTO', 'project_director', 'pmo']

export const REPORT_STATUS_LABELS = {
  draft: 'پیش‌نویس',
  pending_approval: 'در انتظار تأیید',
  approved: 'تأییدشده',
  rejected: 'ردشده',
  published: 'منتشرشده',
  superseded: 'جایگزین‌شده',
}

export const REPORT_STATUS_STYLES = {
  draft: 'bg-slate-100 text-slate-700 dark:bg-slate-700 dark:text-slate-200',
  pending_approval: 'bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-200',
  approved: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-200',
  rejected: 'bg-red-100 text-red-800 dark:bg-red-900/40 dark:text-red-200',
  published: 'bg-indigo-100 text-indigo-800 dark:bg-indigo-900/40 dark:text-indigo-200',
  superseded: 'bg-slate-100 text-slate-500 dark:bg-slate-800 dark:text-slate-400',
}

export const CHECKLIST_STATUS_LABELS = {
  ok: 'تأییدشده / موجود',
  missing: 'ناقص / موجود نیست',
  unknown: 'نامشخص',
  not_applicable: 'موضوعیت ندارد',
}

export const ATTACHMENT_KIND_LABELS = {
  drawing: 'نقشه',
  photo: 'عکس',
  document: 'مدرک',
  other: 'سایر',
}

export const ANCHOR_LABELS = {
  inquiry: 'درخواست',
  lead: 'سرنخ',
  project: 'پروژه',
  site: 'سایت',
}

export const DEFAULT_CHECKLIST_ROWS = [
  { key: 'مالکیت و مجوز محل', status: 'unknown', note: '' },
  { key: 'دسترسی و ظرفیت شبکه', status: 'unknown', note: '' },
  { key: 'وضعیت سازه و سقف', status: 'unknown', note: '' },
  { key: 'سایه‌اندازی و جهت نصب', status: 'unknown', note: '' },
  { key: 'مدارک فنی موجود', status: 'unknown', note: '' },
]

export function canWriteEngineering(user) {
  if (!user) return false
  if (user.is_superuser) return true
  if (user.role_code === 'design_engineer') return true
  return canAny(user, ['can_create_project', 'can_edit_project'])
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

export function formatBytes(size) {
  if (size === null || size === undefined || Number.isNaN(Number(size))) return '—'
  const bytes = Number(size)
  if (bytes < 1024) return `${faNum(bytes)} بایت`
  if (bytes < 1024 * 1024) return `${formatNumber(bytes / 1024, 1)} کیلوبایت`
  return `${formatNumber(bytes / (1024 * 1024), 2)} مگابایت`
}

export function formatDate(value) {
  if (!value) return '—'
  return formatJalali(value)
}

export function memberLabel(member) {
  if (!member) return '—'
  return member.full_name || member.email || `کاربر ${faNum(member.id)}`
}

export function rowsToChecklist(rows) {
  const result = {}
  for (const row of rows || []) {
    const key = String(row.key || '').trim()
    if (!key) continue
    result[key] = {
      status: row.status || 'unknown',
      note: String(row.note || '').trim(),
    }
  }
  return result
}

export function checklistToRows(checklist) {
  if (!checklist || typeof checklist !== 'object' || Array.isArray(checklist)) return []
  return Object.entries(checklist).map(([key, item]) => ({
    key,
    status: item?.status || 'unknown',
    note: item?.note || '',
  }))
}

function parseInputValue(raw) {
  const value = String(raw ?? '').trim()
  if (value === '') return ''
  if (value === 'true') return true
  if (value === 'false') return false
  if (/^-?\d+(\.\d+)?$/.test(value)) return Number(value)
  return value
}

export function rowsToInputs(rows) {
  const result = {}
  for (const row of rows || []) {
    const key = String(row.key || '').trim()
    if (!key) continue
    result[key] = parseInputValue(row.value)
  }
  return result
}

export function inputsToRows(inputs) {
  if (!inputs || typeof inputs !== 'object' || Array.isArray(inputs)) return []
  return Object.entries(inputs).map(([key, value]) => ({
    key,
    value: value !== null && typeof value === 'object' ? JSON.stringify(value) : String(value ?? ''),
  }))
}

export function anchorText(assessment, field) {
  if (!assessment) return ''
  const label = assessment[`${field}_label`]
  if (label) return label
  const id = assessment[field]
  return id ? `#${id}` : ''
}

export function anchorSummary(assessment) {
  if (!assessment) return []
  const result = []
  if (assessment.inquiry) result.push({ field: 'inquiry', label: ANCHOR_LABELS.inquiry, text: anchorText(assessment, 'inquiry') })
  if (assessment.lead) result.push({ field: 'lead', label: ANCHOR_LABELS.lead, text: anchorText(assessment, 'lead') })
  if (assessment.project) result.push({ field: 'project', label: ANCHOR_LABELS.project, text: anchorText(assessment, 'project') })
  if (assessment.site) result.push({ field: 'site', label: ANCHOR_LABELS.site, text: anchorText(assessment, 'site') })
  return result
}

/** Download an authenticated engineering file as a browser blob. */
export async function downloadEngineeringFile(url, fallbackName = 'download') {
  const path = String(url || '').replace(/^\/api(?=\/)/, '')
  const response = await api.get(path, { responseType: 'blob' })
  const blobUrl = URL.createObjectURL(response.data)
  const link = document.createElement('a')
  link.href = blobUrl
  link.download = fallbackName || 'download'
  document.body.appendChild(link)
  link.click()
  link.remove()
  setTimeout(() => URL.revokeObjectURL(blobUrl), 1000)
}
