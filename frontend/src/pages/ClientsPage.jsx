import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import api from '../api/client'

const CARD_STYLE = { background: 'var(--surface)', border: '1px solid var(--border)' }
const INPUT_STYLE = { background: 'var(--surface-alt)', color: 'var(--text)', border: '1px solid var(--border)' }

export default function ClientsPage() {
  const [clients, setClients] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [search, setSearch] = useState('')

  async function load() {
    setLoading(true)
    setError('')
    try {
      const { data } = await api.get('/clients/')
      setClients(Array.isArray(data) ? data : (data.results || []))
    } catch (err) {
      setError('خطا در بارگذاری کارفرماها')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load() }, [])

  const filtered = clients.filter((c) => {
    if (!search) return true
    const q = search.toLowerCase()
    return (
      c.email?.toLowerCase().includes(q) ||
      c.full_name?.toLowerCase().includes(q) ||
      c.company_name?.toLowerCase().includes(q) ||
      c.phone?.includes(q)
    )
  })

  return (
    <div dir="rtl" className="min-h-screen p-6 space-y-4" style={{ background: 'var(--surface-alt)' }}>
      <header className="flex justify-between items-center">
        <div className="flex items-center gap-3">
          <h1 className="text-2xl font-bold" style={{ color: 'var(--text)' }}>کارفرماها</h1>
          <span
            className="px-2 py-0.5 rounded-full text-xs font-bold"
            style={{ background: 'var(--brand-soft)', color: 'var(--brand)' }}
          >
            {filtered.length}
          </span>
        </div>
        <Link
          to="/"
          className="px-4 py-2 rounded-lg border text-sm"
          style={{ borderColor: 'var(--border)', color: 'var(--text)' }}
        >
          بازگشت
        </Link>
      </header>

      <div className="rounded-xl shadow-sm p-4 flex flex-wrap gap-3 items-end" style={CARD_STYLE}>
        <div className="flex-1 min-w-[200px]">
          <label className="block text-xs mb-1" style={{ color: 'var(--text-muted)' }}>جستجو</label>
          <input
            type="text"
            placeholder="نام، شرکت، ایمیل، تلفن..."
            className="w-full rounded-lg px-3 py-2 text-sm"
            style={INPUT_STYLE}
            value={search}
            onChange={(e) => setSearch(e.target.value)}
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
        ) : error ? (
          <div className="p-4 text-red-700 dark:text-red-300 text-sm">{error}</div>
        ) : filtered.length === 0 ? (
          <div className="p-8 text-center" style={{ color: 'var(--text-muted)' }}>کارفرمایی یافت نشد</div>
        ) : (
          <table className="w-full text-sm">
            <thead style={{ background: 'var(--surface-alt)', borderBottom: '1px solid var(--border)' }}>
              <tr>
                <th className="text-right px-4 py-3">#</th>
                <th className="text-right px-4 py-3">نام</th>
                <th className="text-right px-4 py-3">شرکت</th>
                <th className="text-right px-4 py-3">ایمیل</th>
                <th className="text-right px-4 py-3">تلفن</th>
                <th className="text-right px-4 py-3">وضعیت</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((c) => (
                <tr
                  key={c.id}
                  className="hover:bg-slate-50 dark:hover:bg-slate-800/40"
                  style={{ borderBottom: '1px solid var(--border)' }}
                >
                  <td className="px-4 py-3 font-mono text-xs" style={{ color: 'var(--text-muted)' }}>#{c.id}</td>
                  <td className="px-4 py-3 font-medium" style={{ color: 'var(--text)' }}>{c.full_name || '—'}</td>
                  <td className="px-4 py-3" style={{ color: 'var(--text)' }}>{c.company_name || '—'}</td>
                  <td className="px-4 py-3 text-xs" dir="ltr" style={{ color: 'var(--text-muted)' }}>
                    {c.email}
                  </td>
                  <td className="px-4 py-3 text-xs" dir="ltr" style={{ color: 'var(--text-muted)' }}>
                    {c.phone || '—'}
                  </td>
                  <td className="px-4 py-3">
                    <span className={`px-2 py-1 rounded text-xs ${
                      c.is_active
                        ? 'bg-green-100 text-green-800 dark:bg-green-900/40 dark:text-green-200'
                        : 'bg-slate-100 text-slate-700 dark:bg-slate-700 dark:text-slate-200'
                    }`}>
                      {c.is_active ? 'فعال' : 'غیرفعال'}
                    </span>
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
