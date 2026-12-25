import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import api from '../api/client'

const SOURCE_LABELS = { internal: 'داخلی', client: 'کارفرما' }
const SOURCE_STYLE = {
  internal: 'bg-slate-100 text-slate-700 dark:bg-slate-700 dark:text-slate-200',
  client: 'bg-purple-100 text-purple-800 dark:bg-purple-900/40 dark:text-purple-200',
}
const STATUS_LABELS = { open: 'باز', in_progress: 'در حال بررسی', closed: 'بسته' }
const STATUS_STYLE = {
  open: 'bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-200',
  in_progress: 'bg-blue-100 text-blue-800 dark:bg-blue-900/40 dark:text-blue-200',
  closed: 'bg-green-100 text-green-800 dark:bg-green-900/40 dark:text-green-200',
}
const PRIORITY_LABELS = { low: 'کم', normal: 'عادی', high: 'فوری' }

const CARD_STYLE = {
  background: 'var(--surface)',
  border: '1px solid var(--border)',
}
const INPUT_STYLE = {
  background: 'var(--surface-alt)',
  color: 'var(--text)',
  border: '1px solid var(--border)',
}

export default function TicketsPage() {
  const [tickets, setTickets] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [filters, setFilters] = useState({ status: '', source: '' })

  async function load() {
    setLoading(true)
    setError('')
    try {
      const params = {}
      if (filters.status) params.status = filters.status
      if (filters.source) params.source = filters.source
      const { data } = await api.get('/tickets/', { params })
      setTickets(Array.isArray(data) ? data : (data.results || []))
    } catch (err) {
      setError('خطا در بارگذاری تیکت‌ها')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load() }, [filters.status, filters.source])

  return (
    <div dir="rtl" className="min-h-screen p-6 space-y-4" style={{ background: 'var(--surface-alt)' }}>
      <header className="flex justify-between items-center">
        <div className="flex items-center gap-3">
          <h1 className="text-2xl font-bold" style={{ color: 'var(--text)' }}>تیکت‌ها</h1>
          <span
            className="px-2 py-0.5 rounded-full text-xs font-bold"
            style={{ background: 'var(--brand-soft)', color: 'var(--brand)' }}
          >
            {tickets.length}
          </span>
        </div>
        <Link
          to="/"
          className="px-4 py-2 rounded-lg border text-sm"
          style={{ borderColor: 'var(--border)', color: 'var(--text)' }}
        >
          بازگشت به داشبورد
        </Link>
      </header>

      <div className="rounded-xl shadow-sm p-4 flex flex-wrap gap-3 items-center" style={CARD_STYLE}>
        <select
          className="rounded-lg px-3 py-1.5 text-sm"
          style={INPUT_STYLE}
          value={filters.status}
          onChange={(e) => setFilters((f) => ({ ...f, status: e.target.value }))}
        >
          <option value="">همه وضعیت‌ها</option>
          <option value="open">باز</option>
          <option value="in_progress">در حال بررسی</option>
          <option value="closed">بسته</option>
        </select>
        <select
          className="rounded-lg px-3 py-1.5 text-sm"
          style={INPUT_STYLE}
          value={filters.source}
          onChange={(e) => setFilters((f) => ({ ...f, source: e.target.value }))}
        >
          <option value="">همه منابع</option>
          <option value="client">کارفرما</option>
          <option value="internal">داخلی</option>
        </select>
        <button
          onClick={load}
          className="px-4 py-1.5 rounded-lg text-sm"
          style={{ background: 'var(--brand)', color: 'var(--brand-contrast)' }}
        >
          بروزرسانی
        </button>
      </div>

      <div className="rounded-xl shadow-sm overflow-hidden" style={CARD_STYLE}>
        {loading ? (
          <div className="p-8 text-center" style={{ color: 'var(--text-muted)' }}>در حال بارگذاری...</div>
        ) : error ? (
          <div className="p-4 text-red-700 dark:text-red-300 text-sm">{error}</div>
        ) : tickets.length === 0 ? (
          <div className="p-8 text-center" style={{ color: 'var(--text-muted)' }}>تیکتی یافت نشد</div>
        ) : (
          <table className="w-full text-sm">
            <thead style={{ background: 'var(--surface-alt)', borderBottom: '1px solid var(--border)' }}>
              <tr>
                <th className="text-right px-4 py-3">#</th>
                <th className="text-right px-4 py-3">پروژه</th>
                <th className="text-right px-4 py-3">منبع</th>
                <th className="text-right px-4 py-3">موضوع</th>
                <th className="text-right px-4 py-3">وضعیت</th>
                <th className="text-right px-4 py-3">اولویت</th>
                <th className="text-right px-4 py-3">تاریخ</th>
              </tr>
            </thead>
            <tbody>
              {tickets.map((t) => (
                <tr
                  key={t.id}
                  className="hover:bg-slate-50 dark:hover:bg-slate-800/40"
                  style={{ borderBottom: '1px solid var(--border)' }}
                >
                  <td className="px-4 py-3 font-mono text-xs" style={{ color: 'var(--text-muted)' }}>#{t.id}</td>
                  <td className="px-4 py-3 font-mono text-xs" dir="ltr">
                    {t.project_code ? (
                      <Link to={`/projects/${t.project_code}`} style={{ color: 'var(--brand)' }}>
                        {t.project_code}
                      </Link>
                    ) : '—'}
                  </td>
                  <td className="px-4 py-3">
                    <span className={`text-xs px-2 py-0.5 rounded-full ${SOURCE_STYLE[t.source] || ''}`}>
                      {SOURCE_LABELS[t.source] || t.source}
                    </span>
                  </td>
                  <td className="px-4 py-3 max-w-xs">
                    <Link to={`/tickets/${t.id}`} className="font-medium truncate hover:underline block" style={{ color: 'var(--text)' }}>
                      {t.subject}
                    </Link>
                    <div className="text-xs truncate" style={{ color: 'var(--text-muted)' }}>{t.body}</div>
                  </td>
                  <td className="px-4 py-3">
                    <span className={`text-xs px-2 py-0.5 rounded-full ${STATUS_STYLE[t.status] || ''}`}>
                      {STATUS_LABELS[t.status] || t.status}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-xs" style={{ color: 'var(--text-muted)' }}>
                    {PRIORITY_LABELS[t.priority] || t.priority}
                  </td>
                  <td className="px-4 py-3 text-xs whitespace-nowrap" style={{ color: 'var(--text-muted)' }}>
                    {new Date(t.created_at).toLocaleDateString('fa-IR')}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  )
}
