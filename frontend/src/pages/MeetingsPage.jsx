import { useEffect, useState } from 'react'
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

  async function transitionMeeting(mr, status, note) {
    setBusy(mr.id)
    try {
      const action = status === 'approved' ? 'approve' : 'reject'
      await api.post(`/meeting-requests/${mr.id}/transition/`, {
        action,
        reason: action === 'reject' ? note : '',
        response_note: note,
      })
      load()
    } catch (err) {
      alert(err.response?.data?.detail || 'خطا')
    } finally {
      setBusy(null)
    }
  }

  return (
    <div dir="rtl" className="space-y-4" style={{ background: 'var(--surface-alt)' }}>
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
                      transitionMeeting(m, 'approved', note)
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
                      transitionMeeting(m, 'rejected', note)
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
