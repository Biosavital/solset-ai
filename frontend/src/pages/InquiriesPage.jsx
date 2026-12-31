import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { AlertTriangle, Clock, Inbox, RefreshCw, UserX } from 'lucide-react'
import api from '../api/client'
import { faNum, formatJalali } from '../lib/format'
import {
  INQUIRY_STATUS_LABELS,
  INQUIRY_STATUS_STYLES,
  QUALIFICATION_LABELS,
  QUALIFICATION_STYLES,
  TIER_LABELS,
  TIER_STYLES,
  COMPLEXITY_STYLES,
  TRACK_LABELS,
  TRACK_STYLES,
  SLA_LABELS,
  SLA_STYLES,
  INTAKE_LABELS,
  formatKw,
  formatScore,
  labelOf,
} from '../lib/inquiryLabels'

const EMPTY_FILTERS = {
  search: '',
  status: '',
  qualification_status: '',
  priority_tier: '',
  complexity_tier: '',
  track: '',
  overdue: '',
  assigned_to: '',
  ordering: '-created_at',
}

const CARD_STYLE = { background: 'var(--surface)', border: '1px solid var(--border)' }
const INPUT_STYLE = { background: 'var(--surface-alt)', color: 'var(--text)', border: '1px solid var(--border)' }

const STAGES = [
  { key: 'requested', label: 'درخواست‌ها', color: 'var(--brand)' },
  { key: 'assessed', label: 'ارزیابی‌شده', color: 'var(--success)' },
  { key: 'proposed', label: 'پیشنهادی', color: '#6366f1' },
  { key: 'contracted', label: 'قراردادی', color: 'var(--warning)' },
]

function Badge({ value, map, styles }) {
  if (!value) return <span style={{ color: 'var(--text-muted)' }}>—</span>
  return (
    <span className={`inline-block px-2 py-0.5 rounded-full text-xs font-medium whitespace-nowrap ${styles[value] || ''}`}>
      {labelOf(map, value)}
    </span>
  )
}

export default function InquiriesPage() {
  const [filters, setFilters] = useState(EMPTY_FILTERS)
  const [applied, setApplied] = useState(EMPTY_FILTERS)
  const [page, setPage] = useState(1)
  const [rows, setRows] = useState([])
  const [count, setCount] = useState(0)
  const [hasNext, setHasNext] = useState(false)
  const [hasPrev, setHasPrev] = useState(false)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [funnel, setFunnel] = useState(null)
  const [busy, setBusy] = useState(false)

  const loadList = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const params = { page }
      Object.entries(applied).forEach(([key, value]) => {
        if (value) params[key] = value
      })
      const { data } = await api.get('/crm/inquiries/', { params })
      if (Array.isArray(data)) {
        setRows(data)
        setCount(data.length)
        setHasNext(false)
        setHasPrev(false)
      } else {
        setRows(data.results || [])
        setCount(data.count ?? 0)
        setHasNext(Boolean(data.next))
        setHasPrev(Boolean(data.previous))
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'خطا در دریافت درخواست‌ها')
      setRows([])
    } finally {
      setLoading(false)
    }
  }, [applied, page])

  const loadFunnel = useCallback(async () => {
    try {
      const { data } = await api.get('/crm/inquiries/funnel/')
      setFunnel(data)
    } catch {
      setFunnel(null)
    }
  }, [])

  useEffect(() => {
    loadList()
  }, [loadList])

  useEffect(() => {
    loadFunnel()
  }, [loadFunnel])

  function applyFilters(event) {
    event.preventDefault()
    setNotice('')
    setPage(1)
    setApplied({ ...filters })
  }

  function resetFilters() {
    setFilters(EMPTY_FILTERS)
    setApplied(EMPTY_FILTERS)
    setPage(1)
    setNotice('')
  }

  async function refreshAll() {
    await Promise.all([loadList(), loadFunnel()])
  }

  async function bulkAssess() {
    if (!window.confirm('همه درخواست‌های ارزیابی‌نشده قابل ارزیابی شوند؟')) return
    setBusy(true)
    setNotice('')
    setError('')
    try {
      const { data } = await api.post('/crm/inquiries/bulk-assess/', {})
      const skipped = data.skipped?.length || 0
      setNotice(
        `ارزیابی گروهی انجام شد: ${faNum(data.assessed)} درخواست ارزیابی شد` +
        (skipped ? `؛ ${faNum(skipped)} مورد رد شد` : '')
      )
      await refreshAll()
    } catch (err) {
      setError(err.response?.data?.detail || 'خطا در ارزیابی گروهی')
    } finally {
      setBusy(false)
    }
  }

  const field = (key) => ({
    value: filters[key],
    onChange: (e) => setFilters((prev) => ({ ...prev, [key]: e.target.value })),
  })

  return (
    <div dir="rtl" className="space-y-4">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <span
            className="w-10 h-10 rounded-xl flex items-center justify-center"
            style={{ background: 'var(--brand-soft)', color: 'var(--brand)' }}
          >
            <Inbox size={20} aria-hidden="true" />
          </span>
          <div>
            <h1 className="text-2xl font-bold" style={{ color: 'var(--text)' }}>درخواست‌ها و ارزیابی</h1>
            <p className="text-xs" style={{ color: 'var(--text-muted)' }}>
              ارزیابی صلاحیت، اولویت، پیچیدگی و مسیر پیگیری درخواست‌های ورودی
            </p>
          </div>
          <span
            className="px-2 py-0.5 rounded-full text-xs font-bold"
            style={{ background: 'var(--brand-soft)', color: 'var(--brand)' }}
          >
            {faNum(count)}
          </span>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={bulkAssess}
            disabled={busy}
            className="ui-btn ui-btn-primary"
          >
            <RefreshCw size={15} aria-hidden="true" />
            {busy ? 'در حال ارزیابی...' : 'ارزیابی گروهی ارزیابی‌نشده‌ها'}
          </button>
          <button type="button" onClick={refreshAll} className="ui-btn ui-btn-ghost">
            بروزرسانی
          </button>
        </div>
      </header>

      {funnel && (
        <section className="space-y-3" aria-label="قیف درخواست‌ها">
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
            {STAGES.map((stage) => {
              const data = funnel.stages?.[stage.key] || { count: 0, capacity_kw: '0' }
              return (
                <div key={stage.key} className="rounded-xl shadow-sm p-4" style={CARD_STYLE}>
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold" style={{ color: 'var(--text-muted)' }}>
                      {stage.label}
                    </span>
                    <span
                      className="w-2.5 h-2.5 rounded-full"
                      style={{ background: stage.color }}
                      aria-hidden="true"
                    />
                  </div>
                  <div className="mt-2 text-2xl font-extrabold" style={{ color: 'var(--text)' }}>
                    {faNum(data.count)}
                  </div>
                  <div className="text-xs mt-1" style={{ color: 'var(--text-muted)' }}>
                    {formatKw(data.capacity_kw)}
                  </div>
                </div>
              )
            })}
          </div>
          <div className="rounded-xl shadow-sm p-3 flex flex-wrap gap-3 text-xs" style={CARD_STYLE}>
            <span className="inline-flex items-center gap-1.5 font-medium text-red-700 dark:text-red-300">
              <AlertTriangle size={14} aria-hidden="true" />
              عقب‌افتاده: {faNum(funnel.overdue_count)}
            </span>
            <span className="inline-flex items-center gap-1.5 font-medium text-amber-700 dark:text-amber-300">
              <Clock size={14} aria-hidden="true" />
              در انتظار اطلاعات: {faNum(funnel.awaiting_info_count)}
            </span>
            <span className="inline-flex items-center gap-1.5 font-medium" style={{ color: 'var(--text-muted)' }}>
              <UserX size={14} aria-hidden="true" />
              بدون مسئول: {faNum(funnel.unassigned_count)}
            </span>
            <span className="font-medium" style={{ color: 'var(--text-muted)' }}>
              کل درخواست‌ها: {faNum(funnel.total_count)}
            </span>
          </div>
        </section>
      )}

      <form onSubmit={applyFilters} className="rounded-xl shadow-sm p-4 space-y-3" style={CARD_STYLE}>
        <div className="grid grid-cols-2 md:grid-cols-4 xl:grid-cols-8 gap-3 items-end">
          <div className="col-span-2">
            <label className="block text-xs mb-1" style={{ color: 'var(--text-muted)' }}>جستجو</label>
            <input
              type="text"
              placeholder="عنوان، شرکت، نام یا کد..."
              className="w-full rounded-lg px-3 py-2 text-sm"
              style={INPUT_STYLE}
              {...field('search')}
            />
          </div>
          <div>
            <label className="block text-xs mb-1" style={{ color: 'var(--text-muted)' }}>وضعیت</label>
            <select className="w-full rounded-lg px-2 py-2 text-sm" style={INPUT_STYLE} {...field('status')}>
              <option value="">همه</option>
              {Object.entries(INQUIRY_STATUS_LABELS).map(([value, label]) => (
                <option key={value} value={value}>{label}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs mb-1" style={{ color: 'var(--text-muted)' }}>صلاحیت</label>
            <select className="w-full rounded-lg px-2 py-2 text-sm" style={INPUT_STYLE} {...field('qualification_status')}>
              <option value="">همه</option>
              {Object.entries(QUALIFICATION_LABELS).map(([value, label]) => (
                <option key={value} value={value}>{label}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs mb-1" style={{ color: 'var(--text-muted)' }}>اولویت</label>
            <select className="w-full rounded-lg px-2 py-2 text-sm" style={INPUT_STYLE} {...field('priority_tier')}>
              <option value="">همه</option>
              {Object.entries(TIER_LABELS).map(([value, label]) => (
                <option key={value} value={value}>{label}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs mb-1" style={{ color: 'var(--text-muted)' }}>پیچیدگی</label>
            <select className="w-full rounded-lg px-2 py-2 text-sm" style={INPUT_STYLE} {...field('complexity_tier')}>
              <option value="">همه</option>
              {Object.entries(TIER_LABELS).map(([value, label]) => (
                <option key={value} value={value}>{label}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs mb-1" style={{ color: 'var(--text-muted)' }}>مسیر</label>
            <select className="w-full rounded-lg px-2 py-2 text-sm" style={INPUT_STYLE} {...field('track')}>
              <option value="">همه</option>
              {Object.entries(TRACK_LABELS).map(([value, label]) => (
                <option key={value} value={value}>{label}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs mb-1" style={{ color: 'var(--text-muted)' }}>SLA</label>
            <select className="w-full rounded-lg px-2 py-2 text-sm" style={INPUT_STYLE} {...field('overdue')}>
              <option value="">همه</option>
              <option value="true">عقب‌افتاده</option>
              <option value="false">بدون تأخیر</option>
            </select>
          </div>
          <div>
            <label className="block text-xs mb-1" style={{ color: 'var(--text-muted)' }}>مسئول</label>
            <select className="w-full rounded-lg px-2 py-2 text-sm" style={INPUT_STYLE} {...field('assigned_to')}>
              <option value="">همه</option>
              <option value="me">مسئول من</option>
              <option value="unassigned">بدون مسئول</option>
            </select>
          </div>
          <div>
            <label className="block text-xs mb-1" style={{ color: 'var(--text-muted)' }}>مرتب‌سازی</label>
            <select className="w-full rounded-lg px-2 py-2 text-sm" style={INPUT_STYLE} {...field('ordering')}>
              <option value="-created_at">جدیدترین</option>
              <option value="created_at">قدیمی‌ترین</option>
              <option value="-priority_score">بیشترین اولویت</option>
              <option value="priority_score">کمترین اولویت</option>
              <option value="-complexity_score">بیشترین پیچیدگی</option>
              <option value="sla_due_at">نزدیک‌ترین SLA</option>
              <option value="-sla_due_at">دورترین SLA</option>
            </select>
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          <button type="submit" className="ui-btn ui-btn-primary">اعمال فیلتر</button>
          <button type="button" onClick={resetFilters} className="ui-btn ui-btn-ghost">پاک‌کردن فیلترها</button>
        </div>
      </form>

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

      <div className="rounded-xl shadow-sm overflow-hidden" style={CARD_STYLE}>
        {loading ? (
          <div className="p-8 text-center text-sm" style={{ color: 'var(--text-muted)' }}>در حال بارگذاری...</div>
        ) : rows.length === 0 ? (
          <div className="p-8 text-center text-sm" style={{ color: 'var(--text-muted)' }}>درخواستی یافت نشد</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead style={{ background: 'var(--surface-alt)', borderBottom: '1px solid var(--border)' }}>
                <tr>
                  <th className="text-right px-3 py-3 whitespace-nowrap">کد</th>
                  <th className="text-right px-3 py-3">عنوان / متقاضی</th>
                  <th className="text-right px-3 py-3 whitespace-nowrap">ظرفیت</th>
                  <th className="text-right px-3 py-3 whitespace-nowrap">واحد / سایت</th>
                  <th className="text-right px-3 py-3 whitespace-nowrap">ورودی</th>
                  <th className="text-right px-3 py-3">صلاحیت</th>
                  <th className="text-right px-3 py-3">اولویت</th>
                  <th className="text-right px-3 py-3">پیچیدگی</th>
                  <th className="text-right px-3 py-3">مسیر</th>
                  <th className="text-right px-3 py-3">وضعیت</th>
                  <th className="text-right px-3 py-3">مسئول</th>
                  <th className="text-right px-3 py-3">SLA</th>
                  <th className="text-right px-3 py-3 whitespace-nowrap">تاریخ</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((row) => (
                  <tr key={row.id} className="hover:bg-slate-50 dark:hover:bg-slate-800/40" style={{ borderBottom: '1px solid var(--border)' }}>
                    <td className="px-3 py-3 text-xs font-mono whitespace-nowrap" dir="ltr" style={{ color: 'var(--text-muted)' }}>
                      {row.reference}
                    </td>
                    <td className="px-3 py-3">
                      <Link to={`/inquiries/${row.id}`} className="font-medium hover:underline" style={{ color: 'var(--text)' }}>
                        {row.title}
                      </Link>
                      <div className="text-xs mt-0.5" style={{ color: 'var(--text-muted)' }}>
                        {row.full_name}{row.company ? ` — ${row.company}` : ''}
                      </div>
                    </td>
                    <td className="px-3 py-3 whitespace-nowrap" style={{ color: 'var(--text)' }}>
                      {formatKw(row.total_capacity_kw)}
                    </td>
                    <td className="px-3 py-3 whitespace-nowrap text-xs" style={{ color: 'var(--text-muted)' }}>
                      {faNum(row.unit_count)} واحد / {faNum(row.site_count)} سایت
                    </td>
                    <td className="px-3 py-3 whitespace-nowrap text-xs" style={{ color: 'var(--text-muted)' }}>
                      {labelOf(INTAKE_LABELS, row.intake_mode)}
                    </td>
                    <td className="px-3 py-3">
                      <Badge value={row.qualification_status} map={QUALIFICATION_LABELS} styles={QUALIFICATION_STYLES} />
                    </td>
                    <td className="px-3 py-3 whitespace-nowrap">
                      {row.priority_tier ? (
                        <div className="flex items-center gap-1.5">
                          <span className="font-semibold" dir="ltr" style={{ color: 'var(--text)' }}>{formatScore(row.priority_score)}</span>
                          <Badge value={row.priority_tier} map={TIER_LABELS} styles={TIER_STYLES} />
                        </div>
                      ) : (
                        <span style={{ color: 'var(--text-muted)' }}>—</span>
                      )}
                    </td>
                    <td className="px-3 py-3 whitespace-nowrap">
                      {row.complexity_tier ? (
                        <div className="flex items-center gap-1.5">
                          <span className="font-semibold" dir="ltr" style={{ color: 'var(--text)' }}>{formatScore(row.complexity_score)}</span>
                          <Badge value={row.complexity_tier} map={TIER_LABELS} styles={COMPLEXITY_STYLES} />
                        </div>
                      ) : (
                        <span style={{ color: 'var(--text-muted)' }}>—</span>
                      )}
                    </td>
                    <td className="px-3 py-3">
                      <Badge value={row.track} map={TRACK_LABELS} styles={TRACK_STYLES} />
                    </td>
                    <td className="px-3 py-3">
                      <Badge value={row.status} map={INQUIRY_STATUS_LABELS} styles={INQUIRY_STATUS_STYLES} />
                    </td>
                    <td className="px-3 py-3 whitespace-nowrap text-xs" style={{ color: 'var(--text-muted)' }}>
                      {row.assigned_to_name || 'بدون مسئول'}
                    </td>
                    <td className="px-3 py-3">
                      <span className={`inline-block px-2 py-0.5 rounded-full text-xs font-medium whitespace-nowrap ${SLA_STYLES[row.sla_state] || ''}`}>
                        {labelOf(SLA_LABELS, row.sla_state)}
                      </span>
                    </td>
                    <td className="px-3 py-3 text-xs whitespace-nowrap" style={{ color: 'var(--text-muted)' }}>
                      {formatJalali(row.created_at)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <div className="flex items-center justify-between gap-2 px-4 py-3" style={{ borderTop: '1px solid var(--border)' }}>
          <span className="text-xs" style={{ color: 'var(--text-muted)' }}>
            صفحه {faNum(page)} — {faNum(count)} درخواست
          </span>
          <div className="flex gap-2">
            <button
              type="button"
              disabled={!hasPrev || loading}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              className="ui-btn ui-btn-ghost"
            >
              قبلی
            </button>
            <button
              type="button"
              disabled={!hasNext || loading}
              onClick={() => setPage((p) => p + 1)}
              className="ui-btn ui-btn-ghost"
            >
              بعدی
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
