import { Link } from 'react-router-dom'
import {
  AlertTriangle, BarChart3, CalendarClock, CheckCircle2, ClipboardList, FileText,
  Flag, FolderKanban, History, Info, Layers, ListChecks, Receipt, ShieldCheck,
  Ticket, TrendingUp, Truck, Users, Wallet,
} from 'lucide-react'
import { useBranding } from '../../hooks/useBranding'
import {
  AUDIT_ACTION, DOCUMENT_STATUS, LEAD_STATUS, MEETING_STATUS, PAYMENT_STATUS,
  PRIORITY, PROCUREMENT_STATUS, PROJECT_STATUS, TICKET_SOURCE, TICKET_STATUS,
  statusMeta,
} from '../../lib/labels'
import {
  dayLabel, faNum, formatDateTime, formatJalali, formatMoney, formatTime,
} from '../../lib/format'
import {
  EmptyState, ListRow, PhaseProgress, ProgressBar, SectionCard, ToneChip,
} from '../widgets/Widgets'

const BLOCK_ICONS = {
  approvals: ShieldCheck,
  projects: FolderKanban,
  milestones: Flag,
  tickets: Ticket,
  meetings: CalendarClock,
  procurement: Truck,
  documents: FileText,
  reports: BarChart3,
  wbs: Layers,
  tasks: ListChecks,
  leads: TrendingUp,
  payments: Receipt,
  currency: Wallet,
  audit: History,
  team: Users,
}

const FULL_WIDTH_TYPES = new Set([
  'wbs', 'documents', 'leads', 'payments', 'procurement', 'reports', 'audit', 'team',
])

function Code({ children }) {
  return (
    <span className="font-mono text-[11px]" dir="ltr" style={{ color: 'var(--text-muted)' }}>
      {children}
    </span>
  )
}

function ProjectsBlock({ items, block }) {
  const list = items.slice(0, block.limit || 6)
  if (!list.length) return <EmptyState title="پروژه‌ای ثبت نشده است" hint="پس از ایجاد پروژه، وضعیت آن اینجا نمایش داده می‌شود." />
  if (block.layout === 'compact') {
    return (
      <div className="divide-y" style={{ borderColor: 'var(--border)' }}>
        {list.map((p) => {
          const meta = statusMeta(PROJECT_STATUS, p.status)
          const progress = p.weighted_progress ?? p.overall_progress
          return (
            <ListRow key={p.id} to={`/projects/${p.code}`}>
              <div className="flex items-center justify-between gap-3 flex-wrap">
                <div className="min-w-0">
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="font-semibold text-sm truncate">{p.name}</span>
                    <Code>{p.code}</Code>
                  </div>
                  <div className="text-xs mt-1" style={{ color: 'var(--text-muted)' }}>
                    {p.client_name || 'بدون کارفرما'}
                    {p.budget ? ` • بودجه ${formatMoney(p.budget)}` : ''}
                  </div>
                </div>
                <div className="flex items-center gap-3 shrink-0">
                  <div className="w-28">
                    <ProgressBar value={progress} tone={meta.tone === 'danger' ? 'danger' : 'brand'} />
                  </div>
                  <span className="text-xs font-bold w-10 text-left" style={{ fontVariantNumeric: 'tabular-nums' }}>
                    {faNum(Math.round(progress))}٪
                  </span>
                  <ToneChip tone={meta.tone}>{meta.label}</ToneChip>
                </div>
              </div>
            </ListRow>
          )
        })}
      </div>
    )
  }
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 2xl:grid-cols-3 gap-3">
      {list.map((p) => {
        const meta = statusMeta(PROJECT_STATUS, p.status)
        return (
          <Link
            key={p.id}
            to={`/projects/${p.code}`}
            className="rounded-xl p-4 transition-shadow hover:shadow-md block"
            style={{ background: 'var(--surface-2)', border: '1px solid var(--border)', color: 'inherit', textDecoration: 'none' }}
          >
            <div className="flex items-start justify-between gap-2 mb-1">
              <div className="min-w-0">
                <h3 className="font-bold text-sm truncate" style={{ color: 'var(--text)' }}>{p.name}</h3>
                <div className="flex items-center gap-2 mt-0.5 flex-wrap">
                  <Code>{p.code}</Code>
                  <span className="text-[11px] truncate" style={{ color: 'var(--text-muted)' }}>
                    {p.client_name || 'بدون کارفرما'}
                  </span>
                </div>
              </div>
              <ToneChip tone={meta.tone}>{meta.label}</ToneChip>
            </div>

            <div className="mt-3 mb-1 flex items-end justify-between">
              <span className="text-[11px]" style={{ color: 'var(--text-muted)' }}>
                {p.weighted_progress !== null
                  ? 'پیشرفت وزنی WBS'
                  : 'پیشرفت کلی (میانگین فازها)'}
              </span>
              <span className="text-lg font-extrabold leading-none" style={{ color: 'var(--brand)', fontVariantNumeric: 'tabular-nums' }}>
                {faNum(Math.round(p.weighted_progress ?? p.overall_progress))}٪
              </span>
            </div>
            <ProgressBar value={p.weighted_progress ?? p.overall_progress} className="mb-3" />

            <PhaseProgress project={p} emphasis={block.emphasis} />

            <div className="mt-3 pt-2.5 flex items-center justify-between gap-2 text-[11px]"
              style={{ borderTop: '1px solid var(--border)', color: 'var(--text-muted)' }}>
              <span>{faNum(p.milestones_count)} مایلستون</span>
              {p.delay_cause ? (
                <span className="inline-flex items-center gap-1" style={{ color: 'var(--danger)' }}>
                  <AlertTriangle size={12} aria-hidden="true" />
                  <span className="truncate max-w-[140px]" title={p.delay_cause}>{p.delay_cause}</span>
                </span>
              ) : p.end_date ? (
                <span>پایان: {formatJalali(p.end_date)}</span>
              ) : (
                <span>بدون تاریخ پایان</span>
              )}
            </div>
          </Link>
        )
      })}
    </div>
  )
}

function ApprovalsBlock({ items, limit, onAction, busyKey }) {
  const list = items.slice(0, limit || 5)
  if (!list.length) return <EmptyState icon={CheckCircle2} title="تأیید در انتظاری وجود ندارد" hint="همه موارد در صف اقدام شما بررسی شده‌اند." />
  return (
    <div className="space-y-1">
      {list.map((a) => {
        const meta = statusMeta(PROJECT_STATUS, a.status)
        return (
          <div
            key={a.code}
            className="rounded-xl px-3 py-2.5 flex flex-wrap items-center justify-between gap-2"
            style={{ background: 'var(--surface-2)' }}
          >
            <div className="min-w-0">
              <Link to={`/projects/${a.code}`} className="font-semibold text-sm hover:underline block truncate" style={{ color: 'var(--text)' }}>
                {a.name}
              </Link>
              <div className="flex items-center gap-2 mt-1 flex-wrap">
                <Code>{a.code}</Code>
                <ToneChip tone={meta.tone}>{meta.label}</ToneChip>
              </div>
            </div>
            <div className="flex items-center gap-1.5 flex-wrap">
              {a.actions.map((act) => {
                const isReject = String(act.action).includes('reject')
                const key = `${a.code}:${act.action}`
                return (
                  <button
                    key={act.action}
                    type="button"
                    disabled={busyKey === key}
                    onClick={() => onAction?.(a.code, act.action, act.label)}
                    className={isReject ? 'ui-btn ui-btn-ghost !min-h-8 !px-3 !text-xs' : 'ui-btn ui-btn-primary !min-h-8 !px-3 !text-xs'}
                  >
                    {busyKey === key ? 'در حال ثبت...' : act.label}
                  </button>
                )
              })}
            </div>
          </div>
        )
      })}
    </div>
  )
}

function MilestonesBlock({ data, limit, tz }) {
  const overdue = data.sections.milestones_overdue || []
  const upcoming = data.sections.milestones_upcoming || []
  const list = [...overdue, ...upcoming].slice(0, limit || 6)
  if (!list.length) return <EmptyState icon={Flag} title="مایلستون بازی وجود ندارد" hint="مایلستون‌های دارای تاریخ سررسید اینجا نمایش داده می‌شوند." />
  const overdueIds = new Set(overdue.map((m) => m.id))
  return (
    <div className="divide-y" style={{ borderColor: 'var(--border)' }}>
      {list.map((m) => {
        const isOverdue = overdueIds.has(m.id)
        return (
          <div key={m.id} className="py-2.5 px-2 flex items-center justify-between gap-3">
            <div className="min-w-0">
              <div className="flex items-center gap-2">
                <span className="font-medium text-sm truncate">{m.name}</span>
                {isOverdue && <ToneChip tone="danger">عقب‌افتاده</ToneChip>}
              </div>
              <div className="flex items-center gap-2 mt-1 text-[11px]" style={{ color: 'var(--text-muted)' }}>
                <Link to={`/projects/${m.project_code}`} className="hover:underline" style={{ color: 'var(--brand)' }}>
                  {m.project_name}
                </Link>
                <span>•</span>
                <span>سررسید: {formatJalali(m.due_date, tz)}</span>
                {m.weight ? <><span>•</span><span>وزن {faNum(m.weight)}٪</span></> : null}
              </div>
            </div>
            <div className="flex items-center gap-2 shrink-0 w-32">
              <ProgressBar value={m.progress} tone={isOverdue ? 'danger' : m.progress >= 100 ? 'success' : 'brand'} />
              <span className="text-xs font-semibold w-9 text-left" style={{ fontVariantNumeric: 'tabular-nums' }}>
                {faNum(m.progress)}٪
              </span>
            </div>
          </div>
        )
      })}
    </div>
  )
}

function TicketsBlock({ items, limit, tz }) {
  const list = items.slice(0, limit || 6)
  if (!list.length) return <EmptyState icon={Ticket} title="تیکتی ثبت نشده است" />
  return (
    <div className="divide-y" style={{ borderColor: 'var(--border)' }}>
      {list.map((t) => {
        const st = statusMeta(TICKET_STATUS, t.status)
        const src = statusMeta(TICKET_SOURCE, t.source)
        const pr = statusMeta(PRIORITY, t.priority)
        return (
          <ListRow key={t.id} to={`/tickets/${t.id}`}>
            <div className="flex items-start justify-between gap-2">
              <div className="min-w-0">
                <div className="font-medium text-sm truncate">{t.subject}</div>
                <div className="flex items-center gap-2 mt-1 flex-wrap text-[11px]" style={{ color: 'var(--text-muted)' }}>
                  <Code>{t.project_code}</Code>
                  <ToneChip tone={src.tone}>{src.label}</ToneChip>
                  {t.priority === 'high' && <ToneChip tone={pr.tone}>{pr.label}</ToneChip>}
                  <span>{formatJalali(t.created_at, tz)}</span>
                </div>
              </div>
              <ToneChip tone={st.tone}>{st.label}</ToneChip>
            </div>
          </ListRow>
        )
      })}
    </div>
  )
}

function MeetingsBlock({ items, limit, tz }) {
  const list = items.slice(0, limit || 5)
  if (!list.length) return <EmptyState icon={CalendarClock} title="جلسه‌ای درخواست نشده است" />
  return (
    <div className="divide-y" style={{ borderColor: 'var(--border)' }}>
      {list.map((m) => {
        const st = statusMeta(MEETING_STATUS, m.status)
        const d = new Date(m.proposed_date)
        const time = Number.isNaN(d.getTime()) ? '—' : formatTime(d, tz)
        return (
          <ListRow key={m.id} to="/meetings">
            <div className="flex items-start justify-between gap-2">
              <div className="min-w-0">
                <div className="font-medium text-sm truncate">{m.purpose}</div>
                <div className="flex items-center gap-2 mt-1 flex-wrap text-[11px]" style={{ color: 'var(--text-muted)' }}>
                  <Code>{m.project_code}</Code>
                  <span>{formatJalali(m.proposed_date, tz)} • ساعت {time}</span>
                  {m.requester && <span>درخواست: {m.requester}</span>}
                </div>
              </div>
              <ToneChip tone={st.tone}>{st.label}</ToneChip>
            </div>
          </ListRow>
        )
      })}
    </div>
  )
}

function ProcurementBlock({ items, limit, tz, block }) {
  let list = items
  if (block.onlyDelayed) list = list.filter((i) => i.is_overdue || i.status === 'delayed')
  list = list.slice(0, limit || 6)
  if (!list.length) {
    return (
      <EmptyState
        icon={Truck}
        title={block.onlyDelayed ? 'هیچ قلم معوقی وجود ندارد' : 'قلم تدارکاتی ثبت نشده است'}
        hint={block.onlyDelayed ? 'همه اقلام کلیدی طبق برنامه هستند.' : 'اقلام long-lead از طریق پورتال یا پنل ثبت می‌شوند.'}
      />
    )
  }
  return (
    <div className="divide-y" style={{ borderColor: 'var(--border)' }}>
      {list.map((i) => {
        const st = statusMeta(PROCUREMENT_STATUS, i.status)
        return (
          <ListRow key={i.id} to={`/projects/${i.project_code}`}>
            <div className="flex items-start justify-between gap-2">
              <div className="min-w-0">
                <div className="flex items-center gap-2 flex-wrap">
                  <span className="font-medium text-sm truncate">{i.name}</span>
                  {i.is_long_lead && <ToneChip tone="brand">Long-lead</ToneChip>}
                  {i.is_overdue && <ToneChip tone="danger">سررسید گذشته</ToneChip>}
                </div>
                <div className="flex items-center gap-2 mt-1 flex-wrap text-[11px]" style={{ color: 'var(--text-muted)' }}>
                  <Code>{i.project_code}</Code>
                  {i.vendor && <span>{i.vendor}</span>}
                  {i.po_number && <span dir="ltr">PO: {i.po_number}</span>}
                  {i.expected_delivery && (
                    <span style={{ color: i.is_overdue ? 'var(--danger)' : undefined }}>
                      تحویل مورد انتظار: {formatJalali(i.expected_delivery, tz)}
                    </span>
                  )}
                </div>
              </div>
              <ToneChip tone={i.is_overdue ? 'danger' : st.tone}>{st.label}</ToneChip>
            </div>
          </ListRow>
        )
      })}
    </div>
  )
}

function DocumentsBlock({ items, limit, tz, block }) {
  let list = items
  if (block.onlyPending) list = list.filter((d) => d.status !== 'approved')
  list = list.slice(0, limit || 8)
  if (!list.length) return <EmptyState icon={FileText} title="مدرکی ثبت نشده است" />
  return (
    <div className="overflow-x-auto -mx-2">
      <table className="w-full text-sm min-w-[560px]">
        <thead>
          <tr className="text-[11px]" style={{ color: 'var(--text-muted)' }}>
            <th className="text-right font-medium px-3 py-2">مدرک</th>
            <th className="text-right font-medium px-3 py-2">پروژه</th>
            <th className="text-right font-medium px-3 py-2">دیسیپلین</th>
            <th className="text-right font-medium px-3 py-2">رویزن</th>
            <th className="text-right font-medium px-3 py-2">تاریخ برنامه‌ای</th>
            <th className="text-right font-medium px-3 py-2">وضعیت</th>
          </tr>
        </thead>
        <tbody>
          {list.map((d) => {
            const st = statusMeta(DOCUMENT_STATUS, d.status || 'unset')
            return (
              <tr key={d.id} style={{ borderTop: '1px solid var(--border)' }}>
                <td className="px-3 py-2.5">
                  <div className="font-medium truncate max-w-[220px]" title={d.name}>{d.name}</div>
                  {d.doc_number && <div className="text-[11px] font-mono" dir="ltr" style={{ color: 'var(--text-muted)' }}>{d.doc_number}</div>}
                </td>
                <td className="px-3 py-2.5">
                  <Link to={`/projects/${d.project_code}`} className="font-mono text-xs hover:underline" dir="ltr" style={{ color: 'var(--brand)' }}>
                    {d.project_code}
                  </Link>
                </td>
                <td className="px-3 py-2.5 text-xs" style={{ color: 'var(--text-muted)' }}>{d.discipline || '—'}</td>
                <td className="px-3 py-2.5 text-xs" style={{ color: 'var(--text-muted)' }}>{d.revision || '—'}</td>
                <td className="px-3 py-2.5 text-xs whitespace-nowrap" style={{ color: 'var(--text-muted)' }}>
                  {d.planned_date ? formatJalali(d.planned_date, tz) : '—'}
                </td>
                <td className="px-3 py-2.5"><ToneChip tone={st.tone}>{st.label}</ToneChip></td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}

function WbsBlock({ items, limit, tz }) {
  const list = items.slice(0, limit || 12)
  if (!list.length) {
    return (
      <EmptyState
        icon={Layers}
        title="وزن WBS هنوز ثبت نشده است"
        hint="وزن مایلستون‌ها از طریق فایل ورودی پورتال (WBS) بارگذاری می‌شود؛ تا آن زمان پیشرفت وزنی محاسبه نمی‌شود."
      />
    )
  }
  return (
    <div className="overflow-x-auto -mx-2">
      <table className="w-full text-sm min-w-[520px]">
        <thead>
          <tr className="text-[11px]" style={{ color: 'var(--text-muted)' }}>
            <th className="text-right font-medium px-3 py-2">پروژه</th>
            <th className="text-right font-medium px-3 py-2">مایلستون / آیتم WBS</th>
            <th className="text-right font-medium px-3 py-2">وزن</th>
            <th className="text-right font-medium px-3 py-2 w-40">پیشرفت</th>
            <th className="text-right font-medium px-3 py-2">سررسید</th>
          </tr>
        </thead>
        <tbody>
          {list.map((m) => (
            <tr key={m.id} style={{ borderTop: '1px solid var(--border)' }}>
              <td className="px-3 py-2.5">
                <Link to={`/projects/${m.project_code}`} className="font-mono text-xs hover:underline" dir="ltr" style={{ color: 'var(--brand)' }}>
                  {m.project_code}
                </Link>
              </td>
              <td className="px-3 py-2.5 text-sm">{m.name}</td>
              <td className="px-3 py-2.5 text-xs font-semibold" style={{ color: 'var(--text)' }}>{faNum(m.weight)}٪</td>
              <td className="px-3 py-2.5">
                <div className="flex items-center gap-2">
                  <ProgressBar value={m.progress} />
                  <span className="text-xs w-9 text-left" style={{ fontVariantNumeric: 'tabular-nums' }}>{faNum(m.progress)}٪</span>
                </div>
              </td>
              <td className="px-3 py-2.5 text-xs whitespace-nowrap" style={{ color: 'var(--text-muted)' }}>
                {m.due_date ? formatJalali(m.due_date, tz) : '—'}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function ReportsBlock({ items, limit, tz }) {
  const list = items.slice(0, limit || 6)
  if (!list.length) return <EmptyState icon={BarChart3} title="گزارش ماهانه‌ای ثبت نشده است" hint="گزارش‌های ماهانه از طریق پورتال بارگذاری می‌شوند." />
  return (
    <div className="divide-y" style={{ borderColor: 'var(--border)' }}>
      {list.map((r) => (
        <div key={r.id} className="py-2.5 px-2 flex flex-wrap items-center justify-between gap-2">
          <div className="min-w-0">
            <div className="flex items-center gap-2 flex-wrap">
              <span className="font-medium text-sm">دوره {formatJalali(r.period, tz, { day: undefined, month: 'long', year: 'numeric' })}</span>
              <Code>{r.project_code}</Code>
            </div>
            {r.narrative && (
              <p className="text-xs mt-1 line-clamp-2 max-w-2xl" style={{ color: 'var(--text-muted)' }}>{r.narrative}</p>
            )}
          </div>
          <div className="flex items-center gap-1.5 flex-wrap text-[11px]">
            <ToneChip tone="info">E {faNum(r.e_progress)}٪</ToneChip>
            <ToneChip tone="info">P {faNum(r.p_progress)}٪</ToneChip>
            <ToneChip tone="info">C {faNum(r.c_progress)}٪</ToneChip>
            <ToneChip tone="info">F {faNum(r.f_progress)}٪</ToneChip>
            <ToneChip tone="brand">کلی {faNum(r.overall_progress)}٪</ToneChip>
          </div>
        </div>
      ))}
    </div>
  )
}

function TasksBlock({ items, limit, tz }) {
  const list = items.slice(0, limit || 6)
  if (!list.length) return <EmptyState icon={CheckCircle2} title="کار بازی ندارید" hint="وظایف پیگیری CRM اینجا نمایش داده می‌شوند." />
  return (
    <div className="divide-y" style={{ borderColor: 'var(--border)' }}>
      {list.map((t) => (
        <ListRow key={t.id} to="/tasks">
          <div className="flex items-start justify-between gap-2">
            <div className="min-w-0">
              <div className="font-medium text-sm">{t.description}</div>
              <div className="flex items-center gap-2 mt-1 flex-wrap text-[11px]" style={{ color: 'var(--text-muted)' }}>
                <ToneChip tone="muted">{t.activity_type_label}</ToneChip>
                {t.lead_title && <span>سرنخ: {t.lead_title}</span>}
                {t.due_date && (
                  <span style={{ color: t.is_overdue ? 'var(--danger)' : undefined }}>
                    سررسید: {dayLabel(t.due_date, tz)}
                  </span>
                )}
              </div>
            </div>
            {t.is_overdue && <ToneChip tone="danger">عقب‌افتاده</ToneChip>}
          </div>
        </ListRow>
      ))}
    </div>
  )
}

const FUNNEL_ORDER = ['new', 'contacted', 'qualified', 'lost']

function LeadsBlock({ items, limit, tz, block, stats }) {
  const byStatus = stats.leads_by_status || {}
  const funnel = (
    <div className="flex flex-wrap gap-2 mb-2">
      {FUNNEL_ORDER.filter((s) => byStatus[s]).map((s) => {
        const meta = statusMeta(LEAD_STATUS, s)
        return (
          <ToneChip key={s} tone={meta.tone}>
            {meta.label}: {faNum(byStatus[s])}
          </ToneChip>
        )
      })}
    </div>
  )
  if (!items.length) {
    return (
      <div>
        {block.showFunnel && Object.keys(byStatus).length > 0 && funnel}
        <EmptyState icon={TrendingUp} title="سرنخی ثبت نشده است" hint="از دکمه «سرنخ جدید» اولین فرصت فروش را ثبت کنید." />
      </div>
    )
  }
  return (
    <div>
      {block.showFunnel && funnel}
      <div className="divide-y" style={{ borderColor: 'var(--border)' }}>
        {items.slice(0, limit || 6).map((l) => {
          const meta = statusMeta(LEAD_STATUS, l.status)
          return (
            <ListRow key={l.id} to={`/leads/${l.id}`}>
              <div className="flex items-start justify-between gap-2">
                <div className="min-w-0">
                  <div className="font-medium text-sm truncate">{l.title}</div>
                  <div className="flex items-center gap-2 mt-1 flex-wrap text-[11px]" style={{ color: 'var(--text-muted)' }}>
                    <Code>{l.code}</Code>
                    <span>{l.contact_name}</span>
                    {l.owner_name && <span>مسئول: {l.owner_name}</span>}
                    <span>{formatJalali(l.created_at, tz)}</span>
                  </div>
                </div>
                <ToneChip tone={meta.tone}>{meta.label}</ToneChip>
              </div>
            </ListRow>
          )
        })}
      </div>
    </div>
  )
}

function PaymentsBlock({ items, limit, tz }) {
  const list = items.slice(0, limit || 8)
  if (!list.length) return <EmptyState icon={Receipt} title="پرداختی ثبت نشده است" />
  return (
    <div className="overflow-x-auto -mx-2">
      <table className="w-full text-sm min-w-[520px]">
        <thead>
          <tr className="text-[11px]" style={{ color: 'var(--text-muted)' }}>
            <th className="text-right font-medium px-3 py-2">پروژه</th>
            <th className="text-right font-medium px-3 py-2">شماره فاکتور</th>
            <th className="text-right font-medium px-3 py-2">مبلغ</th>
            <th className="text-right font-medium px-3 py-2">سررسید</th>
            <th className="text-right font-medium px-3 py-2">وضعیت</th>
          </tr>
        </thead>
        <tbody>
          {list.map((p) => {
            const st = statusMeta(PAYMENT_STATUS, p.status)
            return (
              <tr key={p.id} style={{ borderTop: '1px solid var(--border)' }}>
                <td className="px-3 py-2.5">
                  <Link to={`/projects/${p.project_code}`} className="font-mono text-xs hover:underline" dir="ltr" style={{ color: 'var(--brand)' }}>
                    {p.project_code}
                  </Link>
                </td>
                <td className="px-3 py-2.5 text-xs font-mono" dir="ltr" style={{ color: 'var(--text-muted)' }}>{p.invoice_no || '—'}</td>
                <td className="px-3 py-2.5 text-xs font-semibold">{formatMoney(p.amount, p.currency)}</td>
                <td className="px-3 py-2.5 text-xs whitespace-nowrap" style={{ color: 'var(--text-muted)' }}>{p.due_date ? formatJalali(p.due_date, tz) : '—'}</td>
                <td className="px-3 py-2.5"><ToneChip tone={st.tone}>{st.label}</ToneChip></td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}

function CurrencyBlock({ currency, tz }) {
  if (!currency) {
    return <EmptyState icon={Wallet} title="نرخ ارز ثبت نشده است" hint="نرخ دلار آزاد و مبادله‌ای از بخش مالی ثبت می‌شود." />
  }
  const rows = [
    { label: 'دلار آزاد', value: currency.usd_free, tone: 'brand' },
    { label: 'دلار مبادله‌ای', value: currency.usd_exchange, tone: 'info' },
  ]
  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
      {rows.map((r) => (
        <div key={r.label} className="rounded-xl p-4" style={{ background: 'var(--surface-2)', border: '1px solid var(--border)' }}>
          <div className="text-xs" style={{ color: 'var(--text-muted)' }}>{r.label}</div>
          <div className="text-xl font-extrabold mt-1" style={{ fontVariantNumeric: 'tabular-nums', color: 'var(--text)' }}>
            {faNum(r.value)} <span className="text-xs font-medium" style={{ color: 'var(--text-muted)' }}>ریال</span>
          </div>
        </div>
      ))}
      {currency.updated_at && (
        <div className="sm:col-span-2 text-[11px]" style={{ color: 'var(--text-muted)' }}>
          آخرین به‌روزرسانی: {formatDateTime(currency.updated_at, tz)}
        </div>
      )}
    </div>
  )
}

function AuditBlock({ items, limit, tz }) {
  const list = items.slice(0, limit || 6)
  if (!list.length) return <EmptyState icon={History} title="فعالیتی ثبت نشده است" />
  return (
    <div className="divide-y" style={{ borderColor: 'var(--border)' }}>
      {list.map((a) => (
        <div key={a.id} className="py-2.5 px-2 flex items-center justify-between gap-3">
          <div className="min-w-0">
            <div className="text-sm">
              <span className="font-medium">{AUDIT_ACTION[a.action] || a.action}</span>
              <span style={{ color: 'var(--text-muted)' }}> روی </span>
              <span className="font-mono text-xs" dir="ltr">{a.model_name}</span>
              {a.object_code && <span className="text-xs" style={{ color: 'var(--text-muted)' }}> «{a.object_code}»</span>}
            </div>
            <div className="text-[11px] mt-0.5" style={{ color: 'var(--text-muted)' }}>
              {a.actor_email || (a.actor_type === 'system' ? 'سیستم' : 'کاربر')} • {formatDateTime(a.created_at, tz)}
            </div>
          </div>
        </div>
      ))}
    </div>
  )
}

function TeamBlock({ team }) {
  if (!team) return <EmptyState icon={Users} title="اطلاعات تیم در دسترس نیست" />
  return (
    <div>
      <div className="flex flex-wrap gap-2">
        {team.roles.map((r) => (
          <ToneChip key={r.code || r.name} tone="muted">
            {r.name}: {faNum(r.users_count)}
          </ToneChip>
        ))}
      </div>
      <div className="mt-3 text-xs" style={{ color: 'var(--text-muted)' }}>
        مجموع {faNum(team.users_count)} عضو فعال در این فضای کاری
      </div>
    </div>
  )
}

/**
 * Renders one configured home-view block from the overview payload.
 */
export default function BlockRenderer({ block, data, onAction, busyKey }) {
  const branding = useBranding()
  const tz = branding?.timezone || 'Asia/Tehran'
  const stats = data?.stats || {}
  const sections = data?.sections || {}
  const type = block.type

  if (type === 'note') {
    return (
      <div
        className="xl:col-span-2 rounded-xl px-4 py-3 flex items-start gap-2.5 text-sm"
        style={{ background: 'var(--info-soft)', color: 'var(--info)', border: '1px solid var(--border)' }}
      >
        <Info size={18} className="shrink-0 mt-0.5" aria-hidden="true" />
        <p>{block.text}</p>
      </div>
    )
  }

  const defs = {
    approvals: { items: sections.approvals || [] },
    projects: { items: sections.projects || [] },
    tickets: { items: sections.tickets || [] },
    meetings: { items: sections.meetings || [] },
    procurement: { items: sections.procurement || [] },
    documents: { items: sections.documents || [] },
    wbs: { items: sections.wbs || [] },
    reports: { items: sections.reports || [] },
    tasks: { items: sections.tasks || [] },
    leads: { items: sections.leads || [] },
    payments: { items: sections.payments || [] },
  }

  const actionByType = {
    tickets: { to: '/tickets', label: 'همه تیکت‌ها' },
    meetings: { to: '/meetings', label: 'همه جلسات' },
    tasks: { to: '/tasks', label: 'همه وظایف' },
    leads: { to: '/leads', label: 'همه سرنخ‌ها' },
    audit: { to: '/audit-logs', label: 'لاگ کامل' },
    team: { to: '/team', label: 'مدیریت تیم' },
    projects: { to: '/projects', label: 'همه پروژه‌ها' },
  }

  let content
  switch (type) {
    case 'projects':
      content = <ProjectsBlock items={defs.projects.items} block={block} />
      break
    case 'approvals':
      content = <ApprovalsBlock items={defs.approvals.items} limit={block.limit} onAction={onAction} busyKey={busyKey} />
      break
    case 'milestones':
      content = <MilestonesBlock data={data} limit={block.limit} tz={tz} />
      break
    case 'tickets':
      content = <TicketsBlock items={defs.tickets.items} limit={block.limit} tz={tz} />
      break
    case 'meetings':
      content = <MeetingsBlock items={defs.meetings.items} limit={block.limit} tz={tz} />
      break
    case 'procurement':
      content = <ProcurementBlock items={defs.procurement.items} limit={block.limit} tz={tz} block={block} />
      break
    case 'documents':
      content = <DocumentsBlock items={defs.documents.items} limit={block.limit} tz={tz} block={block} />
      break
    case 'wbs':
      content = <WbsBlock items={defs.wbs.items} limit={block.limit} tz={tz} />
      break
    case 'reports':
      content = <ReportsBlock items={defs.reports.items} limit={block.limit} tz={tz} />
      break
    case 'tasks':
      content = <TasksBlock items={defs.tasks.items} limit={block.limit} tz={tz} />
      break
    case 'leads':
      content = <LeadsBlock items={defs.leads.items} limit={block.limit} tz={tz} block={block} stats={stats} />
      break
    case 'payments':
      content = <PaymentsBlock items={defs.payments.items} limit={block.limit} tz={tz} />
      break
    case 'currency':
      content = <CurrencyBlock currency={sections.currency} tz={tz} />
      break
    case 'audit':
      content = <AuditBlock items={sections.audit || []} limit={block.limit} tz={tz} />
      break
    case 'team':
      content = <TeamBlock team={sections.team} />
      break
    default:
      content = <EmptyState title="این بخش در دسترس نیست" />
  }

  const isFull = block.full ?? (FULL_WIDTH_TYPES.has(type) || (type === 'projects' && block.layout === 'grid'))
  return (
    <div className={isFull ? 'xl:col-span-2 min-w-0' : 'min-w-0'}>
      <SectionCard
        title={block.title}
        icon={BLOCK_ICONS[type] || ClipboardList}
        action={actionByType[type]}
      >
        {content}
      </SectionCard>
    </div>
  )
}
