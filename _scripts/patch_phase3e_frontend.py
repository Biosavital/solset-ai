"""
Phase 3-E frontend:
  - KpiCard: add `to` prop
  - Dashboard: KPI links + MeetingRequestsWidget
  - New: MeetingRequestsWidget, LeadsPage, ClientsPage, MeetingsPage
  - App.jsx: routes /leads, /clients, /meetings
  - ProjectDetail.jsx: MeetingRequestsTab
Run from: D:\\solset-ir\\source\\frontend
    ..\\backend\\.venv\\Scripts\\python.exe patch_phase3e_frontend.py
"""
from pathlib import Path

ROOT = Path.cwd()
FE = ROOT / "src"


def patch_file(path, old, new, label):
    if not path.exists():
        print(f"  ! MISSING: {path}")
        return
    src = path.read_text(encoding="utf-8")
    if new in src:
        print(f"  = {label}: already")
        return
    if old not in src:
        print(f"  ! {label}: pattern not found")
        return
    src = src.replace(old, new, 1)
    path.write_text(src, encoding="utf-8")
    print(f"  + {label}: patched")


print("=" * 60)
print("PHASE 3-E FRONTEND PATCH")
print("=" * 60)
print()

# ---- 1. KpiCard.jsx ----
print("[1] KpiCard.jsx (rewrite with `to` prop):")

NEW_KPICARD = r'''import { Link } from 'react-router-dom'

export default function KpiCard({ label, value, icon, accent = 'var(--brand)', to }) {
  const content = (
    <>
      <div className="w-11 h-11 rounded-xl flex items-center justify-center text-xl"
           style={{ background: `${accent}20`, color: accent }}>
        {icon}
      </div>
      <div>
        <div className="text-2xl font-bold" style={{ color: 'var(--text)' }} dir="ltr">{value}</div>
        <div className="text-xs" style={{ color: 'var(--text-muted)' }}>{label}</div>
      </div>
    </>
  )

  const baseClass = "rounded-2xl p-5 flex items-center gap-4 border-r-4 shadow-sm"
  const style = { background: 'var(--surface)', borderRightColor: accent }

  if (to) {
    return (
      <Link to={to} className={baseClass + " hover:opacity-90 transition-opacity"} style={style}>
        {content}
      </Link>
    )
  }
  return (
    <div className={baseClass} style={style}>
      {content}
    </div>
  )
}
'''
(FE / "components" / "KpiCard.jsx").write_text(NEW_KPICARD, encoding="utf-8")
print("  + KpiCard.jsx: rewritten")

# ---- 2. MeetingRequestsWidget.jsx ----
print()
print("[2] MeetingRequestsWidget.jsx (new):")

MEETINGS_WIDGET = r'''import { Link } from 'react-router-dom'

const STATUS_LABELS = { pending: 'در انتظار', approved: 'تایید شده', rejected: 'رد شده' }
const STATUS_STYLE = {
  pending: 'bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-200',
  approved: 'bg-green-100 text-green-800 dark:bg-green-900/40 dark:text-green-200',
  rejected: 'bg-red-100 text-red-800 dark:bg-red-900/40 dark:text-red-200',
}
const REQUESTER_LABELS = { user: 'داخلی', client: 'کارفرما' }

const CARD_STYLE = {
  background: 'var(--surface)',
  border: '1px solid var(--border)',
}

export default function MeetingRequestsWidget({ meetings, pendingCount }) {
  return (
    <div className="rounded-2xl shadow-sm overflow-hidden" style={CARD_STYLE}>
      <div
        className="px-5 py-4 flex justify-between items-center"
        style={{ borderBottom: '1px solid var(--border)' }}
      >
        <div className="flex items-center gap-2">
          <h2 className="font-bold" style={{ color: 'var(--text)' }}>
            درخواست‌های جلسه
          </h2>
          {pendingCount > 0 && (
            <span className="text-xs px-2 py-0.5 rounded-full bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-200">
              {pendingCount} در انتظار
            </span>
          )}
        </div>
        <Link
          to="/meetings"
          className="text-xs hover:opacity-80"
          style={{ color: 'var(--text-muted)' }}
        >
          مشاهده همه ←
        </Link>
      </div>

      {(!meetings || meetings.length === 0) ? (
        <div className="p-8 text-center" style={{ color: 'var(--text-muted)' }}>
          درخواستی ثبت نشده
        </div>
      ) : (
        <div>
          {meetings.map((m) => (
            <Link
              key={m.id}
              to={m.project_code ? `/projects/${m.project_code}` : '/meetings'}
              className="block px-5 py-3 hover:bg-slate-50 dark:hover:bg-slate-800/40"
              style={{ borderBottom: '1px solid var(--border)' }}
            >
              <div className="flex justify-between items-start gap-3">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-1">
                    <span className={`text-xs px-2 py-0.5 rounded-full ${STATUS_STYLE[m.status] || ''}`}>
                      {STATUS_LABELS[m.status] || m.status}
                    </span>
                    <span className="text-xs" style={{ color: 'var(--text-muted)' }}>
                      {REQUESTER_LABELS[m.requested_by_type] || m.requested_by_type}
                    </span>
                  </div>
                  <div className="font-medium text-sm truncate" style={{ color: 'var(--text)' }}>
                    {m.purpose}
                  </div>
                  <div className="text-xs mt-1" style={{ color: 'var(--text-muted)' }}>
                    {new Date(m.proposed_date).toLocaleString('fa-IR')}
                  </div>
                </div>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  )
}
'''
(FE / "components" / "MeetingRequestsWidget.jsx").write_text(MEETINGS_WIDGET, encoding="utf-8")
print("  + MeetingRequestsWidget.jsx: created")

# ---- 3. LeadsPage.jsx ----
print()
print("[3] LeadsPage.jsx (new):")

LEADS_PAGE = r'''import { useEffect, useState } from 'react'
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
'''
(FE / "pages" / "LeadsPage.jsx").write_text(LEADS_PAGE, encoding="utf-8")
print("  + LeadsPage.jsx: created")

# ---- 4. ClientsPage.jsx ----
print()
print("[4] ClientsPage.jsx (new):")

CLIENTS_PAGE = r'''import { useEffect, useState } from 'react'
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
'''
(FE / "pages" / "ClientsPage.jsx").write_text(CLIENTS_PAGE, encoding="utf-8")
print("  + ClientsPage.jsx: created")

# ---- 5. MeetingsPage.jsx ----
print()
print("[5] MeetingsPage.jsx (new):")

MEETINGS_PAGE = r'''import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import api from '../api/client'

const STATUS_LABELS = { pending: 'در انتظار', approved: 'تایید شده', rejected: 'رد شده' }
const STATUS_STYLE = {
  pending: 'bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-200',
  approved: 'bg-green-100 text-green-800 dark:bg-green-900/40 dark:text-green-200',
  rejected: 'bg-red-100 text-red-800 dark:bg-red-900/40 dark:text-red-200',
}
const REQUESTER_LABELS = { user: 'داخلی', client: 'کارفرما' }

const CARD_STYLE = { background: 'var(--surface)', border: '1px solid var(--border)' }
const INPUT_STYLE = { background: 'var(--surface-alt)', color: 'var(--text)', border: '1px solid var(--border)' }

export default function MeetingsPage() {
  const [items, setItems] = useState([])
  const [loading, setLoading] = useState(true)
  const [filters, setFilters] = useState({ status: '' })
  const [busy, setBusy] = useState(null)

  async function load() {
    setLoading(true)
    try {
      const params = {}
      if (filters.status) params.status = filters.status
      const { data } = await api.get('/meeting-requests/', { params })
      setItems(Array.isArray(data) ? data : (data.results || []))
    } catch (err) {
      console.error(err)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load() }, [filters.status])

  async function respond(mr, status, note) {
    setBusy(mr.id)
    try {
      await api.post(`/meeting-requests/${mr.id}/respond/`, { status, response_note: note })
      load()
    } catch (err) {
      alert(err.response?.data?.detail || 'خطا')
    } finally {
      setBusy(null)
    }
  }

  return (
    <div dir="rtl" className="min-h-screen p-6 space-y-4" style={{ background: 'var(--surface-alt)' }}>
      <header className="flex justify-between items-center">
        <div className="flex items-center gap-3">
          <h1 className="text-2xl font-bold" style={{ color: 'var(--text)' }}>درخواست‌های جلسه</h1>
          <span
            className="px-2 py-0.5 rounded-full text-xs font-bold"
            style={{ background: 'var(--brand-soft)', color: 'var(--brand)' }}
          >
            {items.length}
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

      <div className="rounded-xl shadow-sm p-4 flex flex-wrap gap-3 items-center" style={CARD_STYLE}>
        <select
          className="rounded-lg px-3 py-1.5 text-sm"
          style={INPUT_STYLE}
          value={filters.status}
          onChange={(e) => setFilters({ status: e.target.value })}
        >
          <option value="">همه وضعیت‌ها</option>
          <option value="pending">در انتظار</option>
          <option value="approved">تایید شده</option>
          <option value="rejected">رد شده</option>
        </select>
        <button
          onClick={load}
          className="px-4 py-1.5 rounded-lg text-sm"
          style={{ background: 'var(--brand)', color: 'var(--brand-contrast)' }}
        >
          بروزرسانی
        </button>
      </div>

      {loading ? (
        <div className="p-8 text-center rounded-xl" style={{ ...CARD_STYLE, color: 'var(--text-muted)' }}>
          در حال بارگذاری...
        </div>
      ) : items.length === 0 ? (
        <div className="p-8 text-center rounded-xl" style={{ ...CARD_STYLE, color: 'var(--text-muted)' }}>
          درخواستی یافت نشد
        </div>
      ) : (
        <div className="space-y-3">
          {items.map((m) => (
            <div key={m.id} className="rounded-xl shadow-sm p-4" style={CARD_STYLE}>
              <div className="flex justify-between items-start gap-3 mb-2">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-1 flex-wrap">
                    <Link
                      to={`/projects/${m.project_code}`}
                      className="text-xs font-mono hover:underline"
                      style={{ color: 'var(--brand)' }}
                      dir="ltr"
                    >
                      {m.project_code}
                    </Link>
                    <span className={`text-xs px-2 py-0.5 rounded-full ${STATUS_STYLE[m.status] || ''}`}>
                      {STATUS_LABELS[m.status] || m.status}
                    </span>
                    <span className="text-xs" style={{ color: 'var(--text-muted)' }}>
                      {REQUESTER_LABELS[m.requested_by_type] || m.requested_by_type}: {m.requested_by_email}
                    </span>
                  </div>
                  <div className="font-medium" style={{ color: 'var(--text)' }}>{m.purpose}</div>
                  <div className="text-xs mt-1" style={{ color: 'var(--text-muted)' }}>
                    زمان پیشنهادی: {new Date(m.proposed_date).toLocaleString('fa-IR')}
                  </div>
                </div>
              </div>

              {m.status === 'pending' && (
                <div className="flex gap-2 mt-3">
                  <button
                    onClick={() => {
                      const note = prompt('توضیح (اختیاری):') || ''
                      respond(m, 'approved', note)
                    }}
                    disabled={busy === m.id}
                    className="px-3 py-1.5 rounded text-xs bg-green-600 hover:bg-green-700 text-white disabled:opacity-50"
                  >
                    تایید
                  </button>
                  <button
                    onClick={() => {
                      const note = prompt('دلیل رد (اجباری):') || ''
                      if (!note.trim()) return
                      respond(m, 'rejected', note)
                    }}
                    disabled={busy === m.id}
                    className="px-3 py-1.5 rounded text-xs bg-red-600 hover:bg-red-700 text-white disabled:opacity-50"
                  >
                    رد
                  </button>
                </div>
              )}

              {m.response_note && (
                <div
                  className="mt-2 text-xs p-2 rounded"
                  style={{ background: 'var(--surface-alt)', color: 'var(--text-muted)' }}
                >
                  پاسخ: {m.response_note}
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
'''
(FE / "pages" / "MeetingsPage.jsx").write_text(MEETINGS_PAGE, encoding="utf-8")
print("  + MeetingsPage.jsx: created")

# ---- 6. Dashboard.jsx ----
print()
print("[6] Dashboard.jsx:")

DASH = FE / "pages" / "Dashboard.jsx"

patch_file(
    DASH,
    "import TicketsWidget from '../components/TicketsWidget'",
    "import TicketsWidget from '../components/TicketsWidget'\nimport MeetingRequestsWidget from '../components/MeetingRequestsWidget'",
    "import MeetingRequestsWidget",
)

patch_file(
    DASH,
    "  const [tickets, setTickets] = useState([])",
    "  const [tickets, setTickets] = useState([])\n  const [meetings, setMeetings] = useState([])",
    "state meetings",
)

patch_file(
    DASH,
    "      api.get('/tickets/'),\n    ]).then(([t, l, a, o, tk]) => {",
    "      api.get('/tickets/'),\n      api.get('/meeting-requests/'),\n    ]).then(([t, l, a, o, tk, mr]) => {",
    "fetch meeting-requests",
)

patch_file(
    DASH,
    "      if (tk.status === 'fulfilled') setTickets(tk.value.data.results ?? tk.value.data)\n      setLoading(false)",
    "      if (tk.status === 'fulfilled') setTickets(tk.value.data.results ?? tk.value.data)\n      if (mr.status === 'fulfilled') setMeetings(mr.value.data.results ?? mr.value.data)\n      setLoading(false)",
    "setMeetings",
)

patch_file(
    DASH,
    "  const openTickets = tickets.filter((t) => t.status === 'open').length",
    "  const openTickets = tickets.filter((t) => t.status === 'open').length\n  const pendingMeetings = meetings.filter((m) => m.status === 'pending').length",
    "pendingMeetings computed",
)

# KPI links
patch_file(
    DASH,
    '<KpiCard label="فضاهای کاری" value={tenants.length} icon="🏢" />',
    '<KpiCard label="فضاهای کاری" value={tenants.length} icon="🏢" to="/settings?tab=tenants" />',
    "KPI فضاهای کاری link",
)
patch_file(
    DASH,
    '<KpiCard label="کاربران" value={totalUsers} icon="👤" accent="#2563eb" />',
    '<KpiCard label="کاربران" value={totalUsers} icon="👤" accent="#2563eb" to="/team" />',
    "KPI کاربران link",
)
patch_file(
    DASH,
    '<KpiCard label="سرنخ‌ها" value={totalLeads} icon="🎯" accent="#16a34a" />',
    '<KpiCard label="سرنخ‌ها" value={totalLeads} icon="🎯" accent="#16a34a" to="/leads" />',
    "KPI سرنخ‌ها link",
)
patch_file(
    DASH,
    '<KpiCard label="کارفرماها" value={totalClients} icon="🤝" accent="#d97706" />',
    '<KpiCard label="کارفرماها" value={totalClients} icon="🤝" accent="#d97706" to="/clients" />',
    "KPI کارفرماها link",
)
patch_file(
    DASH,
    '<KpiCard label="لاگ‌های ممیزی" value={logs.length} icon="📋" accent="#7c3aed" />',
    '<KpiCard label="لاگ‌های ممیزی" value={logs.length} icon="📋" accent="#7c3aed" to="/audit-logs" />',
    "KPI لاگ‌ها link",
)
patch_file(
    DASH,
    '<KpiCard label="تیکت‌های باز" value={openTickets} icon="🎫" accent="#dc2626" />',
    '<KpiCard label="تیکت‌های باز" value={openTickets} icon="🎫" accent="#dc2626" to="/tickets" />',
    "KPI تیکت‌ها link",
)

# layout - combine TicketsWidget + MeetingRequestsWidget
patch_file(
    DASH,
    """      {/* Tickets */}
      <TicketsWidget tickets={tickets.slice(0, 5)} totalCount={tickets.length} />

      {/* Two-column main */}""",
    """      {/* Meetings + Tickets */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <TicketsWidget tickets={tickets.slice(0, 5)} totalCount={tickets.length} />
        <MeetingRequestsWidget meetings={meetings.slice(0, 5)} pendingCount={pendingMeetings} />
      </div>

      {/* Two-column main */}""",
    "MeetingsWidget layout",
)

# ---- 7. App.jsx ----
print()
print("[7] App.jsx (routes /leads, /clients, /meetings):")

APP = FE / "App.jsx"

patch_file(
    APP,
    "import TicketsPage from './pages/TicketsPage'",
    "import TicketsPage from './pages/TicketsPage'\nimport LeadsPage from './pages/LeadsPage'\nimport ClientsPage from './pages/ClientsPage'\nimport MeetingsPage from './pages/MeetingsPage'",
    "import new pages",
)

patch_file(
    APP,
    '<Route path="/tickets" element={<Protected><TicketsPage /></Protected>} />',
    '''<Route path="/tickets" element={<Protected><TicketsPage /></Protected>} />
          <Route path="/leads" element={<Protected><LeadsPage /></Protected>} />
          <Route path="/clients" element={<Protected><ClientsPage /></Protected>} />
          <Route path="/meetings" element={<Protected><MeetingsPage /></Protected>} />''',
    "add 3 new routes",
)

# ---- 8. ProjectDetail.jsx ----
print()
print("[8] ProjectDetail.jsx (MeetingRequests tab):")

PD = FE / "pages" / "ProjectDetail.jsx"

patch_file(
    PD,
    "  { key: 'tickets', label: `تیکت‌ها (${project.tickets_count || 0})` },\n  { key: 'workflow', label: 'گردش کار' },",
    "  { key: 'tickets', label: `تیکت‌ها (${project.tickets_count || 0})` },\n  { key: 'meetings', label: `درخواست جلسه (${project.meeting_requests_count || 0})` },\n  { key: 'workflow', label: 'گردش کار' },",
    "add meetings tab",
)

patch_file(
    PD,
    "        {tab === 'tickets' && <TicketsTab code={code} />}\n        {tab === 'workflow' && <WorkflowTab code={code} onRefresh={() => setRefreshKey(k => k + 1)} />}",
    "        {tab === 'tickets' && <TicketsTab code={code} />}\n        {tab === 'meetings' && <MeetingRequestsTab code={code} />}\n        {tab === 'workflow' && <WorkflowTab code={code} onRefresh={() => setRefreshKey(k => k + 1)} />}",
    "render meetings tab",
)

src = PD.read_text(encoding="utf-8")
if "function MeetingRequestsTab" not in src:
    NEW_COMPONENT = '''

function MeetingRequestsTab({ code }) {
  const [items, setItems] = useState([])
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(null)

  function load() {
    setLoading(true)
    api.get(`/projects/${code}/meeting-requests/`)
      .then(({ data }) => setItems(Array.isArray(data) ? data : (data.results || [])))
      .finally(() => setLoading(false))
  }

  useEffect(() => { load() }, [code])

  async function respond(mr, status, note) {
    setBusy(mr.id)
    try {
      await api.post(`/meeting-requests/${mr.id}/respond/`, { status, response_note: note })
      load()
    } catch (err) {
      alert(err.response?.data?.detail || 'خطا')
    } finally {
      setBusy(null)
    }
  }

  if (loading) return <div className="p-4" style={{ color: 'var(--text-muted)' }}>در حال بارگذاری...</div>
  if (!items.length) return <div className="p-4" style={{ color: 'var(--text-muted)' }}>درخواستی ثبت نشده</div>

  return (
    <div className="space-y-3">
      {items.map((m) => (
        <div key={m.id} className="rounded-xl p-4" style={CARD_STYLE}>
          <div className="flex justify-between items-start gap-3 mb-2">
            <div className="flex-1">
              <div className="font-medium" style={{ color: 'var(--text)' }}>{m.purpose}</div>
              <div className="text-xs mt-1" style={{ color: 'var(--text-muted)' }}>
                پیشنهاد: {new Date(m.proposed_date).toLocaleString('fa-IR')}
                {' · '}
                {m.requested_by_type === 'client' ? 'کارفرما' : 'داخلی'}: {m.requested_by_email}
              </div>
            </div>
            <span
              className="text-xs px-2 py-0.5 rounded-full"
              style={{
                background:
                  m.status === 'pending' ? 'rgba(251,191,36,0.2)' :
                  m.status === 'approved' ? 'rgba(34,197,94,0.2)' :
                  'rgba(239,68,68,0.2)',
                color:
                  m.status === 'pending' ? '#92400e' :
                  m.status === 'approved' ? '#166534' :
                  '#991b1b',
              }}
            >
              {m.status === 'pending' ? 'در انتظار' : m.status === 'approved' ? 'تایید شده' : 'رد شده'}
            </span>
          </div>

          {m.status === 'pending' && (
            <div className="flex gap-2 mt-3">
              <button
                onClick={() => {
                  const note = prompt('توضیح (اختیاری):') || ''
                  respond(m, 'approved', note)
                }}
                disabled={busy === m.id}
                className="px-3 py-1.5 rounded text-xs bg-green-600 hover:bg-green-700 text-white disabled:opacity-50"
              >
                تایید
              </button>
              <button
                onClick={() => {
                  const note = prompt('دلیل رد (اجباری):') || ''
                  if (!note.trim()) return
                  respond(m, 'rejected', note)
                }}
                disabled={busy === m.id}
                className="px-3 py-1.5 rounded text-xs bg-red-600 hover:bg-red-700 text-white disabled:opacity-50"
              >
                رد
              </button>
            </div>
          )}

          {m.response_note && (
            <div className="mt-2 text-xs" style={{ color: 'var(--text-muted)' }}>
              پاسخ: {m.response_note}
            </div>
          )}
        </div>
      ))}
    </div>
  )
}
'''
    src = src.rstrip() + NEW_COMPONENT
    PD.write_text(src, encoding="utf-8")
    print("  + MeetingRequestsTab component: added")
else:
    print("  = MeetingRequestsTab component: already")

print()
print("=" * 60)
print("DONE")
print("=" * 60)
print()
print("Next:")
print("  1) run backend patch_meeting_api.py first")
print("  2) then run this (frontend) patch")
print("  3) browser hard refresh (Ctrl+Shift+R)")