import { faNum } from './format'

export const INQUIRY_STATUS_LABELS = {
  new: 'جدید',
  triaged: 'بررسی‌شده',
  awaiting_info: 'در انتظار اطلاعات',
  converted: 'تبدیل‌شده',
  rejected: 'ردشده',
  spam: 'اسپم',
}

export const INQUIRY_STATUS_STYLES = {
  new: 'bg-blue-100 text-blue-800 dark:bg-blue-900/40 dark:text-blue-200',
  triaged: 'bg-indigo-100 text-indigo-800 dark:bg-indigo-900/40 dark:text-indigo-200',
  awaiting_info: 'bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-200',
  converted: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-200',
  rejected: 'bg-red-100 text-red-800 dark:bg-red-900/40 dark:text-red-200',
  spam: 'bg-slate-200 text-slate-700 dark:bg-slate-700 dark:text-slate-200',
}

export const QUALIFICATION_LABELS = {
  unassessed: 'ارزیابی‌نشده',
  eligible: 'واجد شرایط',
  ineligible: 'غیرواجد شرایط',
  needs_information: 'نیازمند اطلاعات',
}

export const QUALIFICATION_STYLES = {
  unassessed: 'bg-slate-100 text-slate-700 dark:bg-slate-700 dark:text-slate-200',
  eligible: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-200',
  ineligible: 'bg-red-100 text-red-800 dark:bg-red-900/40 dark:text-red-200',
  needs_information: 'bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-200',
}

export const TIER_LABELS = {
  high: 'زیاد',
  medium: 'متوسط',
  low: 'کم',
}

export const TIER_STYLES = {
  high: 'bg-red-100 text-red-800 dark:bg-red-900/40 dark:text-red-200',
  medium: 'bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-200',
  low: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-200',
}

export const COMPLEXITY_STYLES = {
  high: 'bg-purple-100 text-purple-800 dark:bg-purple-900/40 dark:text-purple-200',
  medium: 'bg-sky-100 text-sky-800 dark:bg-sky-900/40 dark:text-sky-200',
  low: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-200',
}

export const TRACK_LABELS = {
  fast: 'مسیر سریع',
  detailed: 'مسیر تفصیلی',
}

export const TRACK_STYLES = {
  fast: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-200',
  detailed: 'bg-indigo-100 text-indigo-800 dark:bg-indigo-900/40 dark:text-indigo-200',
}

export const SLA_LABELS = {
  not_started: 'بدون مسئول',
  on_track: 'در مسیر',
  due_soon: 'نزدیک موعد',
  overdue: 'عقب‌افتاده',
  closed: 'بسته‌شده',
}

export const SLA_STYLES = {
  not_started: 'bg-slate-100 text-slate-600 dark:bg-slate-700 dark:text-slate-300',
  on_track: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-200',
  due_soon: 'bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-200',
  overdue: 'bg-red-100 text-red-800 dark:bg-red-900/40 dark:text-red-200',
  closed: 'bg-slate-200 text-slate-600 dark:bg-slate-700 dark:text-slate-300',
}

export const INTAKE_LABELS = {
  aggregate: 'تجمیعی',
  detailed: 'تفصیلی',
}

export const INSTALLATION_LABELS = {
  ground: 'زمینی',
  roof: 'پشت‌بام',
  other: 'سایر',
}

export const CONTRACT_LABELS = {
  epc: 'EPC',
  epc_f: 'EPC+F',
  turnkey: 'کلید تحویل',
}

export const FINANCING_LABELS = {
  self: 'خودتأمین',
  crowd: 'تأمین جمعی',
  loan: 'وام',
  other: 'سایر',
}

export const SOURCE_LABELS = {
  public_form: 'فرم عمومی',
  referral: 'معرفی',
  event: 'رویداد',
}

export const GATE_SEVERITY_LABELS = {
  hard: 'الزامی',
  missing: 'اطلاعات ناقص',
}

export function formatKw(value) {
  if (value === null || value === undefined || value === '') return '—'
  return `${faNum(Number(value))} کیلووات`
}

export function formatScore(value) {
  if (value === null || value === undefined || value === '') return '—'
  return faNum(Number(value))
}

export function labelOf(map, key) {
  if (!key) return '—'
  return map[key] || key
}
