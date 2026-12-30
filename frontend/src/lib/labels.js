/** Persian labels + semantic tones for backend enum values. */

export const PROJECT_STATUS = {
  draft: { label: 'پیش‌نویس', tone: 'muted' },
  pending_pm: { label: 'در انتظار مدیر پروژه', tone: 'warning' },
  pending_pmo: { label: 'در انتظار PMO', tone: 'warning' },
  approved: { label: 'تأییدشده', tone: 'info' },
  published: { label: 'منتشرشده', tone: 'success' },
}

export const TICKET_STATUS = {
  open: { label: 'باز', tone: 'warning' },
  in_progress: { label: 'در حال بررسی', tone: 'info' },
  closed: { label: 'بسته', tone: 'success' },
}

export const TICKET_SOURCE = {
  internal: { label: 'داخلی', tone: 'muted' },
  client: { label: 'کارفرما', tone: 'brand' },
}

export const PRIORITY = {
  low: { label: 'کم', tone: 'muted' },
  normal: { label: 'عادی', tone: 'info' },
  high: { label: 'فوری', tone: 'danger' },
}

export const MEETING_STATUS = {
  pending: { label: 'در انتظار تأیید', tone: 'warning' },
  approved: { label: 'تأییدشده', tone: 'success' },
  rejected: { label: 'ردشده', tone: 'danger' },
}

export const PROCUREMENT_STATUS = {
  not_started: { label: 'شروع‌نشده', tone: 'muted' },
  po_issued: { label: 'سفارش صادر شد', tone: 'info' },
  in_production: { label: 'در تولید', tone: 'info' },
  in_transit: { label: 'در مسیر حمل', tone: 'warning' },
  delivered: { label: 'تحویل‌شده', tone: 'success' },
  delayed: { label: 'تأخیر', tone: 'danger' },
}

export const PAYMENT_STATUS = {
  pending: { label: 'در انتظار پرداخت', tone: 'warning' },
  paid: { label: 'پرداخت‌شده', tone: 'success' },
  overdue: { label: 'سررسید گذشته', tone: 'danger' },
}

export const DOCUMENT_STATUS = {
  draft: { label: 'پیش‌نویس', tone: 'muted' },
  pending_pm: { label: 'در انتظار تأیید PM', tone: 'warning' },
  pending_pmo: { label: 'در انتظار تأیید PMO', tone: 'warning' },
  submitted: { label: 'ارسال‌شده', tone: 'info' },
  under_review: { label: 'در حال بازبینی', tone: 'warning' },
  approved: { label: 'تأییدشده', tone: 'success' },
  published: { label: 'منتشرشده', tone: 'success' },
  rejected: { label: 'ردشده', tone: 'danger' },
  revised: { label: 'بازنگری‌شده', tone: 'warning' },
  unset: { label: 'بدون وضعیت', tone: 'muted' },
}

export const LEAD_STATUS = {
  new: { label: 'جدید', tone: 'info' },
  contacted: { label: 'تماس گرفته', tone: 'warning' },
  qualified: { label: 'واجد شرایط', tone: 'success' },
  lost: { label: 'از دست رفته', tone: 'danger' },
}

export const AUDIT_ACTION = {
  login: 'ورود',
  logout: 'خروج',
  create: 'ایجاد',
  update: 'ویرایش',
  delete: 'حذف',
  view: 'مشاهده',
}

export const ROLE_LABEL = {
  ceo: 'مدیرعامل',
  CTO: 'مدیر فناوری',
  EM: 'مدیر انرژی',
  project_director: 'مدیر طرح',
  pmo: 'مدیر PMO',
  planner: 'برنامه‌ریز',
  project_manager: 'مدیر پروژه',
  site_supervisor: 'سرپرست کارگاه',
  design_engineer: 'مهندس طراح',
  procurement: 'کارشناس تدارکات',
  qc: 'کنترل کیفیت',
  hse: 'افسر HSE',
  accountant: 'حسابدار',
  sales: 'کارشناس فروش',
  other: 'سایر',
  client: 'کارفرما',
}

export function statusMeta(map, value) {
  return map[value] || { label: value || '—', tone: 'muted' }
}
