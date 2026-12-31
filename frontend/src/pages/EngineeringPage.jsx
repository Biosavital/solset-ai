import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { Plus, RefreshCw, Search, Wrench } from 'lucide-react'
import { fetchAll } from '../lib/fetchAll'
import { useAuth } from '../context/AuthContext'
import { faNum, formatDateTime } from '../lib/format'
import {
  ANCHOR_LABELS,
  REPORT_STATUS_LABELS,
  REPORT_STATUS_STYLES,
  anchorSummary,
  canWriteEngineering,
  flattenErrors,
} from '../lib/engineering'
import AssessmentForm from '../components/engineering/AssessmentForm'

const CARD_STYLE = {
  background: 'var(--surface)',
  border: '1px solid var(--border)',
}

const INPUT_STYLE = {
  background: 'var(--surface-alt)',
  color: 'var(--text)',
  border: '1px solid var(--border)',
}

const STATUS_FILTERS = [
  { value: '', label: 'همه وضعیت‌ها' },
  { value: 'none', label: 'بدون گزارش' },
  { value: 'draft', label: REPORT_STATUS_LABELS.draft },
  { value: 'pending_approval', label: REPORT_STATUS_LABELS.pending_approval },
  { value: 'approved', label: REPORT_STATUS_LABELS.approved },
  { value: 'published', label: REPORT_STATUS_LABELS.published },
  { value: 'rejected', label: REPORT_STATUS_LABELS.rejected },
]

function StatusBadge({ status }) {
  if (!status) {
    return <span className="text-xs" style={{ color: 'var(--text-muted)' }}>بدون گزارش</span>
  }
  return (
    <span className={`ui-chip ${REPORT_STATUS_STYLES[status] || 'bg-slate-100 text-slate-700 dark:bg-slate-700 dark:text-slate-200'}`}>
      {REPORT_STATUS_LABELS[status] || status}
    </span>
  )
}

function StatCard({ label, value, accent }) {
  return (
    <div className="rounded-xl px-4 py-3" style={CARD_STYLE}>
      <div className="text-[11px]" style={{ color: 'var(--text-muted)' }}>{label}</div>
      <div className="text-2xl font-extrabold mt-1" style={{ color: accent || 'var(--text)' }}>{faNum(value)}</div>
    </div>
  )
}

export default function EngineeringPage() {
  const { user } = useAuth()
  const navigate = useNavigate()
  const canWrite = canWriteEngineering(user)

  const [searchParams, setSearchParams] = useSearchParams()
  const [assessments, setAssessments] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  const [search, setSearch] = useState('')
  const [anchorFilter, setAnchorFilter] = useState('')
  const [statusFilter, setStatusFilter] = useState('')

  const [formOpen, setFormOpen] = useState(false)
  const [formAnchor, setFormAnchor] = useState({})

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const rows = await fetchAll('/engineering/assessments/')
      setAssessments(rows)
    } catch (err) {
      setError(flattenErrors(err, 'خطا در دریافت ارزیابی‌های مهندسی.'))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    load()
  }, [load])

  useEffect(() => {
    if (searchParams.get('new') !== '1' || !canWrite) return
    const anchor = {}
    for (const key of ['inquiry', 'lead', 'project', 'site']) {
      const value = searchParams.get(key)
      if (value) anchor[key] = value
    }
    setFormAnchor(anchor)
    setFormOpen(true)
    setSearchParams({}, { replace: true })
  }, [searchParams, setSearchParams, canWrite])

  const stats = useMemo(() => {
    const withPublished = assessments.filter((item) => item.published_report_version).length
    const pending = assessments.filter((item) => item.latest_report_status === 'pending_approval').length
    const withoutReport = assessments.filter((item) => !item.reports_count).length
    return { withPublished, pending, withoutReport }
  }, [assessments])

  const filtered = useMemo(() => {
    const term = search.trim().toLowerCase()
    return assessments.filter((item) => {
      if (anchorFilter && !item[anchorFilter]) return false
      if (statusFilter === 'none' && item.latest_report_status) return false
      if (statusFilter && statusFilter !== 'none' && item.latest_report_status !== statusFilter) return false
      if (term) {
        const haystack = [
          item.title,
          item.scope_summary,
          item.inquiry_label,
          item.lead_label,
          item.project_label,
          item.site_label,
          item.responsible_engineer_name,
          item.assigned_approver_name,
        ].filter(Boolean).join(' ').toLowerCase()
        if (!haystack.includes(term)) return false
      }
      return true
    })
  }, [assessments, search, anchorFilter, statusFilter])

  function openCreate() {
    setNotice('')
    setFormAnchor({})
    setFormOpen(true)
  }

  function handleSaved(saved) {
    setFormOpen(false)
    setFormAnchor({})
    setNotice('ارزیابی مهندسی با موفقیت ثبت شد.')
    if (saved?.id) navigate(`/engineering/${saved.id}`)
    else load()
  }

  return (
    <div dir="rtl" className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold flex items-center gap-2" style={{ color: 'var(--text)' }}>
            <Wrench size={20} aria-hidden="true" />
            ارزیابی‌های مهندسی
          </h1>
          <p className="text-xs mt-1" style={{ color: 'var(--text-muted)' }}>
            ارزیابی فنی انسانی درخواست‌ها، سرنخ‌ها و پروژه‌ها؛ گزارش‌ها نسخه‌بندی می‌شوند و تأیید و انتشار فقط دستی است.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button type="button" onClick={load} disabled={loading} className="ui-btn ui-btn-ghost">
            <RefreshCw size={15} aria-hidden="true" />
            بروزرسانی
          </button>
          {canWrite && (
            <button type="button" onClick={openCreate} className="ui-btn ui-btn-primary">
              <Plus size={16} aria-hidden="true" />
              ارزیابی جدید
            </button>
          )}
        </div>
      </div>

      {notice && (
        <div className="rounded-xl px-4 py-3 text-sm" style={{ background: 'var(--success-soft)', color: 'var(--success)' }} role="status">
          {notice}
        </div>
      )}
      {error && (
        <div className="rounded-xl px-4 py-3 text-sm" style={{ background: 'var(--danger-soft)', color: 'var(--danger)' }} role="alert">
          {error}
        </div>
      )}

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
        <StatCard label="کل ارزیابی‌ها" value={assessments.length} />
        <StatCard label="دارای گزارش منتشرشده" value={stats.withPublished} accent="var(--success)" />
        <StatCard label="در انتظار تأیید" value={stats.pending} accent="var(--warning)" />
        <StatCard label="بدون گزارش" value={stats.withoutReport} />
      </div>

      <section className="rounded-xl shadow-sm p-4 space-y-3" style={CARD_STYLE}>
        <div className="grid grid-cols-1 md:grid-cols-12 gap-2">
          <div className="relative md:col-span-5">
            <span className="absolute right-3 top-1/2 -translate-y-1/2" style={{ color: 'var(--text-muted)' }} aria-hidden="true">
              <Search size={16} />
            </span>
            <input
              type="search"
              className="ui-input pr-9"
              style={INPUT_STYLE}
              placeholder="جستجو در عنوان، لنگرها، مهندس مسئول..."
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              aria-label="جستجو در ارزیابی‌های مهندسی"
            />
          </div>
          <select
            className="ui-input md:col-span-3"
            style={INPUT_STYLE}
            value={anchorFilter}
            onChange={(event) => setAnchorFilter(event.target.value)}
            aria-label="فیلتر نوع لنگر"
          >
            <option value="">همه لنگرها</option>
            <option value="inquiry">{ANCHOR_LABELS.inquiry}</option>
            <option value="lead">{ANCHOR_LABELS.lead}</option>
            <option value="project">{ANCHOR_LABELS.project}</option>
            <option value="site">{ANCHOR_LABELS.site}</option>
          </select>
          <select
            className="ui-input md:col-span-3"
            style={INPUT_STYLE}
            value={statusFilter}
            onChange={(event) => setStatusFilter(event.target.value)}
            aria-label="فیلتر وضعیت آخرین گزارش"
          >
            {STATUS_FILTERS.map((option) => (
              <option key={option.value || 'all'} value={option.value}>{option.label}</option>
            ))}
          </select>
          <div className="md:col-span-1 flex items-center justify-end text-xs" style={{ color: 'var(--text-muted)' }}>
            {faNum(filtered.length)} مورد
          </div>
        </div>

        {loading && assessments.length === 0 ? (
          <div className="py-12 text-center text-sm" style={{ color: 'var(--text-muted)' }}>در حال بارگذاری...</div>
        ) : assessments.length === 0 ? (
          <div className="py-12 text-center space-y-3">
            <Wrench size={36} className="mx-auto" style={{ color: 'var(--text-muted)' }} aria-hidden="true" />
            <p className="text-sm font-medium" style={{ color: 'var(--text)' }}>هنوز ارزیابی مهندسی ثبت نشده است.</p>
            <p className="text-xs" style={{ color: 'var(--text-muted)' }}>
              از صفحه درخواست یا سرنخ نیز می‌توانید ارزیابی مهندسی متصل ایجاد کنید.
            </p>
            {canWrite && (
              <button type="button" onClick={openCreate} className="ui-btn ui-btn-primary">
                <Plus size={16} aria-hidden="true" />
                ایجاد اولین ارزیابی
              </button>
            )}
          </div>
        ) : filtered.length === 0 ? (
          <div className="py-10 text-center text-sm" style={{ color: 'var(--text-muted)' }}>
            موردی با این فیلترها یافت نشد.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm min-w-[920px]">
              <thead>
                <tr style={{ color: 'var(--text-muted)', borderBottom: '1px solid var(--border)' }}>
                  <th className="text-right py-2.5 px-3 font-medium">عنوان</th>
                  <th className="text-right py-2.5 px-3 font-medium">لنگرها</th>
                  <th className="text-right py-2.5 px-3 font-medium">مهندس مسئول</th>
                  <th className="text-right py-2.5 px-3 font-medium">تأییدکننده</th>
                  <th className="text-right py-2.5 px-3 font-medium">آخرین گزارش</th>
                  <th className="text-right py-2.5 px-3 font-medium">پیوست‌ها</th>
                  <th className="text-right py-2.5 px-3 font-medium">به‌روزرسانی</th>
                  <th className="text-right py-2.5 px-3 font-medium"></th>
                </tr>
              </thead>
              <tbody>
                {filtered.map((item) => {
                  const anchors = anchorSummary(item)
                  return (
                    <tr key={item.id} style={{ borderBottom: '1px solid var(--border)', color: 'var(--text)' }}>
                      <td className="py-3 px-3 align-top">
                        <Link to={`/engineering/${item.id}`} className="font-bold ui-link">
                          {item.title}
                        </Link>
                        <div className="text-[11px] mt-0.5" style={{ color: 'var(--text-muted)' }}>
                          شناسه {faNum(item.id)}
                        </div>
                      </td>
                      <td className="py-3 px-3 align-top">
                        <div className="flex flex-wrap gap-1">
                          {anchors.length ? anchors.map((anchor) => (
                            <span
                              key={anchor.field}
                              className="ui-chip"
                              style={{ background: 'var(--surface-alt)', color: 'var(--text-muted)', border: '1px solid var(--border)' }}
                              title={`${anchor.label}: ${anchor.text}`}
                            >
                              {anchor.label}: {anchor.text}
                            </span>
                          )) : <span style={{ color: 'var(--text-muted)' }}>—</span>}
                        </div>
                      </td>
                      <td className="py-3 px-3 align-top">{item.responsible_engineer_name || '—'}</td>
                      <td className="py-3 px-3 align-top">{item.assigned_approver_name || '—'}</td>
                      <td className="py-3 px-3 align-top">
                        <div className="flex flex-col items-start gap-1">
                          <StatusBadge status={item.latest_report_status} />
                          {item.latest_report_version && (
                            <span className="text-[11px]" style={{ color: 'var(--text-muted)' }}>
                              نسخه {faNum(item.latest_report_version)}
                              {item.published_report_version
                                ? ` • منتشرشده: نسخه ${faNum(item.published_report_version)}`
                                : ''}
                            </span>
                          )}
                        </div>
                      </td>
                      <td className="py-3 px-3 align-top">{faNum(item.attachments_count || 0)}</td>
                      <td className="py-3 px-3 align-top text-xs" style={{ color: 'var(--text-muted)' }}>
                        {formatDateTime(item.updated_at)}
                      </td>
                      <td className="py-3 px-3 align-top text-left">
                        <Link to={`/engineering/${item.id}`} className="ui-btn ui-btn-ghost min-h-9 py-1 px-3 text-xs">
                          مشاهده
                        </Link>
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {formOpen && (
        <AssessmentForm
          assessment={null}
          initialAnchor={formAnchor}
          onClose={() => {
            setFormOpen(false)
            setFormAnchor({})
          }}
          onSaved={handleSaved}
        />
      )}
    </div>
  )
}
