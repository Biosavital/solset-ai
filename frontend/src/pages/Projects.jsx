import { useEffect, useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import api from '../api/client'

const STATUS_LABELS = {
  draft: 'پیش‌نویس',
  pending_pm: 'در انتظار PM',
  pending_pmo: 'در انتظار PMO',
  approved: 'تایید شده',
  published: 'منتشر شده',
}

const STATUS_COLORS = {
  draft: 'bg-slate-100 text-slate-700 dark:bg-slate-700 dark:text-slate-200',
  pending_pm: 'bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-200',
  pending_pmo: 'bg-orange-100 text-orange-800 dark:bg-orange-900/40 dark:text-orange-200',
  approved: 'bg-blue-100 text-blue-800 dark:bg-blue-900/40 dark:text-blue-200',
  published: 'bg-green-100 text-green-800 dark:bg-green-900/40 dark:text-green-200',
}

export default function Projects() {
  const navigate = useNavigate()
  const [projects, setProjects] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [statusFilter, setStatusFilter] = useState('')
  const [search, setSearch] = useState('')

  async function load() {
    setLoading(true)
    setError('')
    try {
      const { data } = await api.get('/projects/')
      setProjects(Array.isArray(data) ? data : (data.results || []))
    } catch (err) {
      setError('خطا در بارگذاری پروژه‌ها')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load() }, [])

  const filtered = projects.filter(p => {
    if (statusFilter && p.status !== statusFilter) return false
    if (search) {
      const q = search.toLowerCase()
      return p.code.toLowerCase().includes(q) || p.name.toLowerCase().includes(q)
    }
    return true
  })

  const avg = (p) => Math.round((p.e_progress + p.p_progress + p.c_progress + p.f_progress) / 4)

  return (
    <div dir="rtl" className="min-h-screen">
      <header className="flex justify-between items-center">
        <div className="flex items-center gap-3">
          <h1 className="text-2xl font-bold" style={{ color: 'var(--text)' }}>پروژه‌ها</h1>
          <span className="px-2 py-0.5 rounded-full text-xs font-bold"
                style={{ background: 'var(--brand-soft)', color: 'var(--brand)' }}>
            Phase G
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

      <main className="max-w-7xl mx-auto px-4 py-6 space-y-4">
        <div
          className="rounded-xl shadow-sm p-4 flex flex-wrap gap-3 items-end"
          style={{ background: 'var(--surface)', border: '1px solid var(--border)' }}
        >
          <div>
            <label className="block text-xs mb-1" style={{ color: 'var(--text-muted)' }}>وضعیت</label>
            <select
              className="rounded-lg px-3 py-2 text-sm"
              style={{
                background: 'var(--surface-alt)',
                color: 'var(--text)',
                border: '1px solid var(--border)',
              }}
              value={statusFilter}
              onChange={e => setStatusFilter(e.target.value)}
            >
              <option value="">همه</option>
              <option value="draft">پیش‌نویس</option>
              <option value="pending_pm">در انتظار PM</option>
              <option value="pending_pmo">در انتظار PMO</option>
              <option value="approved">تایید شده</option>
              <option value="published">منتشر شده</option>
            </select>
          </div>
          <div className="flex-1 min-w-[200px]">
            <label className="block text-xs mb-1" style={{ color: 'var(--text-muted)' }}>جستجو</label>
            <input
              type="text"
              placeholder="کد یا نام..."
              className="w-full rounded-lg px-3 py-2 text-sm"
              style={{
                background: 'var(--surface-alt)',
                color: 'var(--text)',
                border: '1px solid var(--border)',
              }}
              value={search}
              onChange={e => setSearch(e.target.value)}
            />
          </div>
          <button
            onClick={load}
            className="text-sm px-4 py-2 rounded-lg hover:opacity-90"
            style={{
              background: 'var(--brand)',
              color: 'var(--brand-contrast)',
            }}
          >
            بروزرسانی
          </button>
        </div>

        <div
          className="rounded-xl shadow-sm overflow-hidden"
          style={{ background: 'var(--surface)', border: '1px solid var(--border)' }}
        >
          {loading ? (
            <div className="p-8 text-center" style={{ color: 'var(--text-muted)' }}>در حال بارگذاری...</div>
          ) : error ? (
            <div className="p-4 text-sm text-red-700 dark:text-red-300 bg-red-50 dark:bg-red-900/20">{error}</div>
          ) : filtered.length === 0 ? (
            <div className="p-8 text-center" style={{ color: 'var(--text-muted)' }}>پروژه‌ای یافت نشد</div>
          ) : (
            <table className="w-full text-sm">
              <thead style={{ background: 'var(--surface-alt)', borderBottom: '1px solid var(--border)' }}>
                <tr>
                  <th className="text-right px-4 py-3">کد</th>
                  <th className="text-right px-4 py-3">نام</th>
                  <th className="text-right px-4 py-3">کارفرما</th>
                  <th className="text-right px-4 py-3">وضعیت</th>
                  <th className="text-right px-4 py-3">پیشرفت</th>
                  <th className="text-right px-4 py-3">بودجه</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map(p => (
                  <tr
                    key={p.id}
                    onClick={() => navigate(`/projects/${p.code}`)}
                    className="cursor-pointer hover:opacity-90"
                    style={{ borderBottom: '1px solid var(--border)' }}
                  >
                    <td className="px-4 py-3 font-mono" style={{ color: 'var(--text-muted)' }} dir="ltr">{p.code}</td>
                    <td className="px-4 py-3 font-medium">{p.name}</td>
                    <td className="px-4 py-3">{p.client_name || '—'}</td>
                    <td className="px-4 py-3">
                      <span className={`text-xs px-2 py-1 rounded-full ${STATUS_COLORS[p.status] || ''}`}>
                        {STATUS_LABELS[p.status] || p.status}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2">
                        <div className="w-16 rounded-full h-2 overflow-hidden" style={{ background: 'var(--surface-alt)' }}>
                          <div className="h-full" style={{ width: `${avg(p)}%`, background: 'var(--brand)' }} />
                        </div>
                        <span className="text-xs" style={{ color: 'var(--text-muted)' }}>{avg(p)}%</span>
                      </div>
                    </td>
                    <td className="px-4 py-3 font-mono text-xs" dir="ltr" style={{ color: 'var(--text-muted)' }}>
                      {p.budget ? `${Number(p.budget).toLocaleString()} ${p.currency}` : '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </main>
    </div>
  )
}
