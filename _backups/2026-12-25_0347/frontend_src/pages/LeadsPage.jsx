import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import api from '../api/client'

const STATUS_LABEL = { new: 'جدید', contacted: 'تماس گرفته', qualified: 'واجد شرایط', lost: 'از دست رفته' }
const STATUS_STYLE = {
  new: 'bg-blue-100 text-blue-800 dark:bg-blue-900/40 dark:text-blue-200',
  contacted: 'bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-200',
  qualified: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-200',
  lost: 'bg-red-100 text-red-800 dark:bg-red-900/40 dark:text-red-200',
}

const CARD_STYLE = { background: 'var(--surface)', border: '1px solid var(--border)' }
const INPUT_STYLE = { background: 'var(--surface-alt)', color: 'var(--text)', border: '1px solid var(--border)' }

export default function LeadsPage() {
  const [leads, setLeads] = useState([])
  const [loading, setLoading] = useState(true)
  const [filters, setFilters] = useState({ status: '', search: '' })

  async function load() {
    setLoading(true)
    try {
      const { data } = await api.get('/crm/leads/', { params: { all: 'true' } })
      setLeads(Array.isArray(data) ? data : (data.results || []))
    } catch (err) {
      console.error(err)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load() }, [])

  const filtered = leads.filter((l) => {
    if (filters.status && l.status !== filters.status) return false
    if (filters.search) {
      const q = filters.search.toLowerCase()
      return (
        l.title?.toLowerCase().includes(q) ||
        l.code?.toLowerCase().includes(q) ||
        l.contact_name?.toLowerCase().includes(q)
      )
    }
    return true
  })

  return (
    <div dir="rtl" className="min-h-screen p-6 space-y-4" style={{ background: 'var(--surface-alt)' }}>
      <header className="flex justify-between items-center">
        <div className="flex items-center gap-3">
          <h1 className="text-2xl font-bold" style={{ color: 'var(--text)' }}>سرنخ‌ها</h1>
          <span
            className="px-2 py-0.5 rounded-full text-xs font-bold"
            style={{ background: 'var(--brand-soft)', color: 'var(--brand)' }}
          >
            {filtered.length}
          </span>
        </div>
        <div className="flex items-center gap-2">
          <Link
            to="/leads/new"
            className="px-4 py-2 rounded-lg text-sm"
            style={{ background: 'var(--brand)', color: 'var(--brand-contrast)' }}
          >
            + سرنخ جدید
          </Link>
          <Link
            to="/"
            className="px-4 py-2 rounded-lg border text-sm"
            style={{ borderColor: 'var(--border)', color: 'var(--text)' }}
          >
            بازگشت
          </Link>
        </div>
      </header>

      <div className="rounded-xl shadow-sm p-4 flex flex-wrap gap-3 items-end" style={CARD_STYLE}>
        <div>
          <label className="block text-xs mb-1" style={{ color: 'var(--text-muted)' }}>وضعیت</label>
          <select
            className="rounded-lg px-3 py-2 text-sm"
            style={INPUT_STYLE}
            value={filters.status}
            onChange={(e) => setFilters((f) => ({ ...f, status: e.target.value }))}
          >
            <option value="">همه</option>
            <option value="new">جدید</option>
            <option value="contacted">تماس گرفته</option>
            <option value="qualified">واجد شرایط</option>
            <option value="lost">از دست رفته</option>
          </select>
        </div>
        <div className="flex-1 min-w-[200px]">
          <label className="block text-xs mb-1" style={{ color: 'var(--text-muted)' }}>جستجو</label>
          <input
            type="text"
            placeholder="عنوان، کد یا نام..."
            className="w-full rounded-lg px-3 py-2 text-sm"
            style={INPUT_STYLE}
            value={filters.search}
            onChange={(e) => setFilters((f) => ({ ...f, search: e.target.value }))}
          />
        </div>
        <button
          onClick={load}
          className="px-4 py-2 rounded-lg text-sm"
          style={{ background: 'var(--brand)', color: 'var(--brand-contrast)' }}
        >
          بروزرسانی
        </button>
      </div>

      <div className="rounded-xl shadow-sm overflow-hidden" style={CARD_STYLE}>
        {loading ? (
          <div className="p-8 text-center" style={{ color: 'var(--text-muted)' }}>در حال بارگذاری...</div>
        ) : filtered.length === 0 ? (
          <div className="p-8 text-center" style={{ color: 'var(--text-muted)' }}>سرنخی یافت نشد</div>
        ) : (
          <table className="w-full text-sm">
            <thead style={{ background: 'var(--surface-alt)', borderBottom: '1px solid var(--border)' }}>
              <tr>
                <th className="text-right px-4 py-3">کد</th>
                <th className="text-right px-4 py-3">عنوان</th>
                <th className="text-right px-4 py-3">تماس</th>
                <th className="text-right px-4 py-3">وضعیت</th>
                <th className="text-right px-4 py-3">پیشرفت</th>
                <th className="text-right px-4 py-3">تاریخ</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((l) => (
                <tr
                  key={l.id}
                  className="hover:bg-slate-50 dark:hover:bg-slate-800/40"
                  style={{ borderBottom: '1px solid var(--border)' }}
                >
                  <td className="px-4 py-3 text-xs font-mono" dir="ltr" style={{ color: 'var(--text-muted)' }}>
                    {l.code}
                  </td>
                  <td className="px-4 py-3">
                    <Link
                      to={`/leads/${l.id}`}
                      className="font-medium hover:underline"
                      style={{ color: 'var(--text)' }}
                    >
                      {l.title}
                    </Link>
                  </td>
                  <td className="px-4 py-3" style={{ color: 'var(--text)' }}>
                    {l.contact_name}
                    <span className="block text-xs" dir="ltr" style={{ color: 'var(--text-muted)' }}>
                      {l.phone}
                    </span>
                  </td>
                  <td className="px-4 py-3">
                    <span className={`px-2 py-1 rounded text-xs ${STATUS_STYLE[l.status] || ''}`}>
                      {STATUS_LABEL[l.status] || l.status}
                    </span>
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex items-center gap-2">
                      <div className="w-16 h-1.5 rounded-full overflow-hidden" style={{ background: 'var(--surface-alt)' }}>
                        <div
                          className="h-full rounded-full"
                          style={{ width: `${l.progress_percent}%`, background: 'var(--brand)' }}
                        />
                      </div>
                      <span className="text-xs" dir="ltr" style={{ color: 'var(--text-muted)' }}>
                        {l.progress_percent}%
                      </span>
                    </div>
                  </td>
                  <td className="px-4 py-3 text-xs whitespace-nowrap" dir="ltr" style={{ color: 'var(--text-muted)' }}>
                    {new Date(l.created_at).toLocaleDateString('fa-IR')}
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
