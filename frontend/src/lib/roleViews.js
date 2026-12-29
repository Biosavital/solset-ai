import {
  AlertTriangle, BarChart3, Building2, CalendarClock, CheckCircle2,
  ClipboardList, FileText, Flag, FolderKanban, Gauge, HardHat, History, Layers,
  ListChecks, PenTool, Receipt, Rocket, Settings, ShieldAlert, ShieldCheck, Sparkles,
  Ticket, TrendingUp, Truck, Users, Wallet, Wrench,
} from 'lucide-react'

/**
 * Stat card definitions. A stat is rendered only when the matching key exists
 * in `overview.stats` (which the backend already scopes by permission).
 */
export const STAT_DEFS = {
  projects_total: { label: 'پروژه‌ها', icon: FolderKanban, tone: 'brand', to: '/projects' },
  avg_weighted_progress: { label: 'میانگین پیشرفت وزنی', icon: Gauge, tone: 'info', suffix: '٪' },
  avg_overall_progress: { label: 'میانگین پیشرفت کلی', icon: Gauge, tone: 'info', suffix: '٪' },
  milestones_upcoming: { label: 'مایلستون‌های پیش‌رو', icon: Flag, tone: 'info' },
  milestones_overdue: { label: 'مایلستون‌های عقب‌افتاده', icon: AlertTriangle, tone: 'danger' },
  tickets_active: { label: 'تیکت‌های فعال', icon: Ticket, tone: 'warning', to: '/tickets' },
  meetings_pending: { label: 'جلسات در انتظار', icon: CalendarClock, tone: 'warning', to: '/meetings' },
  tasks_open: { label: 'وظایف باز', icon: ListChecks, tone: 'info', to: '/tasks' },
  tasks_overdue: { label: 'وظایف معوق', icon: AlertTriangle, tone: 'danger', to: '/tasks' },
  procurement_total: { label: 'اقلام تدارکات', icon: Truck, tone: 'info' },
  procurement_delayed: { label: 'اقلام معوق تدارکات', icon: AlertTriangle, tone: 'danger' },
  procurement_delivered: { label: 'اقلام تحویل‌شده', icon: CheckCircle2, tone: 'success' },
  documents_total: { label: 'مدارک', icon: FileText, tone: 'info' },
  documents_pending: { label: 'مدارک در انتظار', icon: FileText, tone: 'warning' },
  reports_total: { label: 'گزارش‌های ماهانه', icon: BarChart3, tone: 'info' },
  leads_total: { label: 'سرنخ‌ها', icon: TrendingUp, tone: 'success', to: '/leads' },
  payments_pending: { label: 'پرداخت‌های در انتظار', icon: Receipt, tone: 'warning' },
  payments_overdue: { label: 'پرداخت‌های معوق', icon: AlertTriangle, tone: 'danger' },
  payments_paid: { label: 'پرداخت‌های انجام‌شده', icon: CheckCircle2, tone: 'success' },
  team_users: { label: 'اعضای تیم', icon: Users, tone: 'brand', to: '/team' },
}

export const ROLE_VIEW_META = {
  executive: { label: 'نمای مدیریت', icon: Sparkles, emoji: '👑' },
  technical: { label: 'حاکمیت فنی', icon: Wrench, emoji: '🛠️' },
  development: { label: 'توسعه و مجوزها', icon: Rocket, emoji: '🚀' },
  portfolio: { label: 'پورتفوی طرح‌ها', icon: Layers, emoji: '🗂️' },
  governance: { label: 'حاکمیت پروژه', icon: ShieldCheck, emoji: '🛡️' },
  planning: { label: 'برنامه‌ریزی و کنترل', icon: ClipboardList, emoji: '📐' },
  delivery: { label: 'فرماندهی پروژه', icon: FolderKanban, emoji: '🎯' },
  site: { label: 'نمای کارگاه', icon: HardHat, emoji: '👷' },
  design: { label: 'میز طراحی', icon: PenTool, emoji: '✏️' },
  procurement: { label: 'قیف تدارکات', icon: Truck, emoji: '🚚' },
  quality: { label: 'میز کیفیت', icon: CheckCircle2, emoji: '✅' },
  hse: { label: 'میز HSE', icon: ShieldAlert, emoji: '🦺' },
  finance: { label: 'مالی', icon: Wallet, emoji: '💳' },
  crm: { label: 'CRM', icon: TrendingUp, emoji: '📈' },
  general: { label: 'کارهای من', icon: ListChecks, emoji: '🧭' },
}

/**
 * Standard beta home view per role code (`Role.home_view`). Views are
 * configuration over the shared widget kit — no per-role copies of code.
 */
export const ROLE_VIEWS = {
  executive: {
    title: 'نمای مدیریت',
    subtitle: 'تصویر کلان سازمان؛ پروژه‌ها، مالی، تیم و ریسک‌های کلیدی',
    stats: [
      'projects_total', 'avg_weighted_progress', 'milestones_overdue', 'tickets_active',
      'leads_total', 'payments_overdue', 'team_users',
    ],
    blocks: [
      { type: 'approvals', title: 'نیازمند تصمیم شما', limit: 5 },
      { type: 'projects', title: 'پورتفوی پروژه‌ها', limit: 6, layout: 'grid' },
      { type: 'milestones', title: 'مایلستون‌های کلیدی', limit: 6 },
      { type: 'leads', title: 'قیف فروش', limit: 5, showFunnel: true },
      { type: 'payments', title: 'وضعیت پرداخت‌ها', limit: 5 },
      { type: 'tickets', title: 'تیکت‌های فعال', limit: 5 },
      { type: 'audit', title: 'آخرین فعالیت‌ها', limit: 6 },
      { type: 'team', title: 'ترکیب تیم', limit: 0 },
    ],
    actions: ['new_lead', 'settings', 'audit_logs'],
  },
  technical: {
    title: 'حاکمیت فنی',
    subtitle: 'رهبری فنی و مهندسی؛ مدارک، تأییدهای فنی و سلامت سیستم',
    stats: [
      'projects_total', 'avg_overall_progress', 'documents_pending', 'documents_total',
      'tickets_active', 'milestones_overdue',
    ],
    blocks: [
      { type: 'approvals', title: 'تأییدهای در انتظار', limit: 5 },
      { type: 'documents', title: 'وضعیت مدارک مهندسی', limit: 8 },
      { type: 'projects', title: 'پیشرفت مهندسی پروژه‌ها', limit: 6, layout: 'grid', emphasis: 'E' },
      { type: 'tickets', title: 'تیکت‌های فنی', limit: 6 },
      { type: 'wbs', title: 'پیشرفت WBS', limit: 8 },
      { type: 'audit', title: 'لاگ سیستم', limit: 6 },
    ],
    actions: ['settings', 'audit_logs', 'new_lead'],
  },
  development: {
    title: 'توسعه و مجوزها',
    subtitle: 'توسعه کسب‌وکار انرژی؛ مجوزها، مایلستون‌ها و ارتباط با کارفرما',
    stats: [
      'projects_total', 'milestones_upcoming', 'milestones_overdue', 'documents_pending',
      'meetings_pending', 'tickets_active',
    ],
    blocks: [
      { type: 'projects', title: 'طرح‌های در توسعه', limit: 6, layout: 'grid' },
      { type: 'milestones', title: 'مایلستون‌ها و مجوزها', limit: 6 },
      { type: 'documents', title: 'مدارک مجوز و توسعه', limit: 6 },
      { type: 'meetings', title: 'جلسات با کارفرما', limit: 6 },
      { type: 'tickets', title: 'تیکت‌های باز', limit: 6 },
    ],
    actions: ['new_lead', 'invite'],
  },
  portfolio: {
    title: 'پورتفوی طرح‌ها',
    subtitle: 'پیشرفت وزنی طرح‌ها، تأخیرها و هشدارهای پورتفوی',
    stats: [
      'projects_total', 'avg_weighted_progress', 'milestones_overdue',
      'procurement_delayed', 'tickets_active',
    ],
    blocks: [
      { type: 'projects', title: 'طرح‌های تحت مدیریت', limit: 9, layout: 'grid' },
      { type: 'approvals', title: 'تأییدهای مرحله‌ای', limit: 5 },
      { type: 'milestones', title: 'مایلستون‌های عقب‌افتاده و نزدیک', limit: 7 },
      { type: 'procurement', title: 'هشدارهای تدارکات', limit: 6, onlyDelayed: true },
      { type: 'reports', title: 'گزارش‌های ماهانه', limit: 5 },
      { type: 'tickets', title: 'تیکت‌های فعال', limit: 5 },
    ],
    actions: ['new_lead', 'invite'],
  },
  governance: {
    title: 'حاکمیت پروژه',
    subtitle: 'وضعیت گردشکار، صف تأیید نهایی، stage-gate و انطباق گزارش‌ها',
    stats: [
      'projects_total', 'avg_weighted_progress', 'milestones_overdue',
      'reports_total', 'tickets_active',
    ],
    blocks: [
      { type: 'approvals', title: 'صف تأیید نهایی (stage-gate)', limit: 8 },
      { type: 'projects', title: 'وضعیت گردشکار پروژه‌ها', limit: 6, layout: 'grid' },
      { type: 'reports', title: 'گزارش‌های ماهانه ثبت‌شده', limit: 6 },
      { type: 'wbs', title: 'پوشش وزن WBS', limit: 10 },
      { type: 'audit', title: 'لاگ ممیزی', limit: 6 },
      { type: 'tickets', title: 'تیکت‌های فعال', limit: 5 },
    ],
    actions: ['audit_logs'],
  },
  planning: {
    title: 'برنامه‌ریزی و کنترل',
    subtitle: 'WBS، پیشرفت وزنی، مایلستون‌ها و گزارش‌های ماهانه',
    stats: [
      'projects_total', 'avg_weighted_progress', 'milestones_upcoming',
      'milestones_overdue', 'reports_total',
    ],
    blocks: [
      { type: 'wbs', title: 'ساختار شکست کار و وزن‌ها', limit: 12 },
      { type: 'milestones', title: 'مایلستون‌های پیش‌رو و عقب‌افتاده', limit: 8 },
      { type: 'projects', title: 'پیشرفت پروژه‌ها', limit: 6, layout: 'grid' },
      { type: 'reports', title: 'گزارش‌های عملکرد ماهانه', limit: 6 },
      { type: 'approvals', title: 'در انتظار اقدام', limit: 4 },
    ],
    actions: ['new_lead'],
  },
  delivery: {
    title: 'فرماندهی پروژه',
    subtitle: 'اجرای روزمره پروژه‌ها؛ مایلستون‌ها، تیکت‌ها، جلسات و هماهنگی کارفرما',
    stats: [
      'projects_total', 'milestones_upcoming', 'milestones_overdue',
      'procurement_delayed', 'tickets_active', 'meetings_pending', 'tasks_open',
    ],
    blocks: [
      { type: 'projects', title: 'پروژه‌های من', limit: 6, layout: 'grid' },
      { type: 'approvals', title: 'در انتظار تأیید من', limit: 5 },
      { type: 'milestones', title: 'مایلستون‌های نزدیک و عقب‌افتاده', limit: 6 },
      { type: 'tickets', title: 'تیکت‌های فعال', limit: 6 },
      { type: 'meetings', title: 'جلسات', limit: 5 },
      { type: 'procurement', title: 'هشدارهای تدارکات', limit: 5, onlyDelayed: true },
      { type: 'documents', title: 'مدارک در انتظار', limit: 5, onlyPending: true },
    ],
    actions: ['new_lead', 'invite'],
  },
  site: {
    title: 'نمای کارگاه',
    subtitle: 'نظارت میدانی بر اجرا؛ پیشرفت C، مایلستون‌های کارگاهی و موارد میدانی',
    stats: [
      'projects_total', 'avg_overall_progress', 'milestones_upcoming',
      'milestones_overdue', 'tickets_active',
    ],
    blocks: [
      { type: 'projects', title: 'پروژه‌های در اجرا', limit: 6, layout: 'grid', emphasis: 'C' },
      { type: 'milestones', title: 'مایلستون‌های کارگاهی', limit: 6 },
      { type: 'tickets', title: 'موارد میدانی', limit: 6 },
      { type: 'meetings', title: 'جلسات و بازدیدها', limit: 5 },
      { type: 'tasks', title: 'کارهای من', limit: 6 },
    ],
    actions: [],
  },
  design: {
    title: 'میز طراحی',
    subtitle: 'مدارک تخصص من، پیشرفت مهندسی (E) و تیکت‌های مرتبط',
    stats: [
      'projects_total', 'avg_overall_progress', 'documents_pending',
      'documents_total', 'tickets_active',
    ],
    blocks: [
      { type: 'documents', title: 'مدارک مهندسی', limit: 10 },
      { type: 'projects', title: 'پیشرفت مهندسی (E)', limit: 6, layout: 'grid', emphasis: 'E' },
      { type: 'milestones', title: 'مایلستون‌های تحویل مدارک', limit: 5 },
      { type: 'tickets', title: 'تیکت‌های مرتبط', limit: 5 },
      { type: 'tasks', title: 'کارهای من', limit: 5 },
    ],
    actions: [],
  },
  procurement: {
    title: 'قیف تدارکات',
    subtitle: 'اقلام کلیدی از صدور سفارش تا تحویل و پیگیری موارد معوق',
    stats: ['procurement_total', 'procurement_delayed', 'procurement_delivered', 'projects_total'],
    blocks: [
      { type: 'procurement', title: 'اقلام کلیدی (Long-lead)', limit: 12 },
      { type: 'projects', title: 'پروژه‌های مرتبط', limit: 4, layout: 'compact' },
      { type: 'tasks', title: 'پیگیری‌های من', limit: 5 },
    ],
    actions: [],
  },
  quality: {
    title: 'میز کیفیت',
    subtitle: 'بازبینی کیفیت مدارک و آمادگی تحویل‌شدنی‌ها',
    stats: ['documents_total', 'documents_pending', 'tickets_active', 'projects_total'],
    blocks: [
      { type: 'documents', title: 'صف بازبینی مدارک', limit: 10 },
      { type: 'tickets', title: 'تیکت‌های کیفیت', limit: 6 },
      { type: 'projects', title: 'پروژه‌ها', limit: 4, layout: 'compact' },
      { type: 'milestones', title: 'مایلستون‌های تحویل', limit: 5 },
    ],
    actions: [],
  },
  hse: {
    title: 'میز HSE',
    subtitle: 'ایمنی، بهداشت و محیط زیست؛ پیگیری موارد ایمنی و جلسات',
    stats: ['tickets_active', 'meetings_pending', 'projects_total', 'tasks_open'],
    blocks: [
      { type: 'note', text: 'ماژول اختصاصی HSE هنوز فعال نشده است؛ موارد ایمنی را از طریق تیکت‌ها و جلسات پروژه پیگیری کنید.' },
      { type: 'tickets', title: 'تیکت‌های ایمنی و میدانی', limit: 8 },
      { type: 'meetings', title: 'جلسات', limit: 5 },
      { type: 'projects', title: 'پروژه‌ها', limit: 4, layout: 'compact' },
      { type: 'tasks', title: 'کارهای من', limit: 5 },
    ],
    actions: [],
  },
  finance: {
    title: 'مالی',
    subtitle: 'پرداخت‌های سررسید، نرخ ارز و اطلاعات مالی پروژه‌ها',
    stats: ['payments_pending', 'payments_overdue', 'payments_paid', 'projects_total'],
    blocks: [
      { type: 'currency', title: 'نرخ ارز', limit: 0 },
      { type: 'payments', title: 'پرداخت‌ها', limit: 10 },
      { type: 'projects', title: 'بودجه پروژه‌ها', limit: 6, layout: 'compact' },
      { type: 'tasks', title: 'کارهای من', limit: 5 },
    ],
    actions: [],
  },
  crm: {
    title: 'CRM',
    subtitle: 'مدیریت سرنخ‌ها و فرصت‌های فروش تا تبدیل به پروژه',
    stats: ['leads_total', 'tasks_open', 'tasks_overdue', 'projects_total'],
    blocks: [
      { type: 'leads', title: 'سرنخ‌ها', limit: 8, showFunnel: true },
      { type: 'tasks', title: 'وظایف پیگیری', limit: 8 },
      { type: 'projects', title: 'پروژه‌های جاری', limit: 4, layout: 'compact' },
      { type: 'meetings', title: 'جلسات', limit: 5 },
    ],
    actions: ['new_lead'],
  },
  general: {
    title: 'کارهای من',
    subtitle: 'پروژه‌ها، تیکت‌ها، جلسات و وظایف در دسترس شما',
    stats: ['projects_total', 'tickets_active', 'meetings_pending', 'tasks_open'],
    blocks: [
      { type: 'projects', title: 'پروژه‌ها', limit: 4, layout: 'compact' },
      { type: 'tickets', title: 'تیکت‌های اخیر', limit: 5 },
      { type: 'meetings', title: 'جلسات', limit: 5 },
      { type: 'tasks', title: 'کارهای من', limit: 6 },
    ],
    actions: [],
  },
}

export function getViewConfig(view) {
  return ROLE_VIEWS[view] || ROLE_VIEWS.general
}

export function getViewMeta(view) {
  return ROLE_VIEW_META[view] || ROLE_VIEW_META.general
}

export function roleIcon(view) {
  return getViewMeta(view).icon || Building2
}

export function safeIcon(icon) {
  return icon || ClipboardList
}

export const NAV_ICONS = { Settings, History, Users, Ticket, CalendarClock, FolderKanban }
