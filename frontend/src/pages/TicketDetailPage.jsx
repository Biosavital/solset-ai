import { useEffect, useState } from 'react'
import { useParams, Link } from 'react-router-dom'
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
const AUTHOR_LABELS = { user: 'ادمین', client: 'کارفرما', unknown: 'نامعلوم' }
const TICKET_ACTIONS = { in_progress: 'start', closed: 'close', open: 'reopen' }

const CARD_STYLE = { background: 'var(--surface)', border: '1px solid var(--border)' }
const INPUT_STYLE = { background: 'var(--surface-alt)', color: 'var(--text)', border: '1px solid var(--border)' }
const BTN_BRAND = { background: 'var(--brand)', color: 'var(--brand-contrast)' }

export default function TicketDetailPage() {
  const { id } = useParams()
  const [ticket, setTicket] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [reply, setReply] = useState('')
  const [busy, setBusy] = useState('')

  async function load() {
    setLoading(true)
    setError('')
    try {
      const { data } = await api.get(`/tickets/${id}/`)
      setTicket(data)
    } catch (err) {
      if (err.response?.status === 404) setError('تیکت یافت نشد')
      else setError('خطا در بارگذاری تیکت')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load() }, [id])

  async function sendReply(e) {
    e.preventDefault()
    if (!reply.trim()) return
    setBusy('reply')
    try {
      await api.post(`/tickets/${id}/messages/`, { body: reply })
      setReply('')
      await load()
    } catch (err) {
      alert(err.response?.data?.detail || 'خطا در ارسال پاسخ')
    } finally {
      setBusy('')
    }
  }

  async function setStatus(newStatus) {
    setBusy(newStatus)
    try {
      await api.post(`/tickets/${id}/transition/`, { action: TICKET_ACTIONS[newStatus] })
      await load()
    } catch (err) {
      alert(err.response?.data?.detail || 'خطا در تغییر وضعیت')
    } finally {
      setBusy('')
    }
  }

  if (loading) {
    return (
      <div dir="rtl" className="space-y-6" style={{ background: 'var(--surface-alt)' }}>
        <div className="text-center py-8" style={{ color: 'var(--text-muted)' }}>در حال بارگذاری...</div>
      </div>
    )
  }

  if (error || !ticket) {
    return (
      <div dir="rtl" className="space-y-6" style={{ background: 'var(--surface-alt)' }}>
        <div className="max-w-3xl mx-auto">
          <div className="p-4 rounded-lg bg-red-50 text-red-700 dark:bg-red-900/20 dark:text-red-300 mb-4">
            {error || 'تیکت یافت نشد'}
          </div>
          <Link to="/tickets" className="text-sm hover:underline" style={{ color: 'var(--brand)' }}>
            بازگشت به لیست تیکت‌ها
          </Link>
        </div>
      </div>
    )
  }

  return (
    <div dir="rtl" className="space-y-6" style={{ background: 'var(--surface-alt)' }}>
      <div className="max-w-3xl mx-auto space-y-4">
        <div className="flex justify-between items-center">
          <Link to="/tickets" className="text-sm hover:underline" style={{ color: 'var(--brand)' }}>
            ← بازگشت به تیکت‌ها
          </Link>
          {ticket.project_code && (
            <Link
              to={`/projects/${ticket.project_code}`}
              className="text-sm font-mono hover:underline"
              style={{ color: 'var(--brand)' }}
              dir="ltr"
            >
              {ticket.project_code}
            </Link>
          )}
        </div>

        <div className="rounded-xl shadow-sm p-6" style={CARD_STYLE}>
          <div className="flex justify-between items-start gap-3 mb-4">
            <div>
              <div className="flex items-center gap-2 mb-2 flex-wrap">
                <span className="text-xs font-mono" style={{ color: 'var(--text-muted)' }}>#{ticket.id}</span>
                <span className={`text-xs px-2 py-0.5 rounded-full ${SOURCE_STYLE[ticket.source] || ''}`}>
                  {SOURCE_LABELS[ticket.source] || ticket.source}
                </span>
                <span className={`text-xs px-2 py-0.5 rounded-full ${STATUS_STYLE[ticket.status] || ''}`}>
                  {STATUS_LABELS[ticket.status] || ticket.status}
                </span>
                <span className="text-xs" style={{ color: 'var(--text-muted)' }}>
                  اولویت: {PRIORITY_LABELS[ticket.priority] || ticket.priority}
                </span>
              </div>
              <h1 className="text-xl font-bold" style={{ color: 'var(--text)' }}>{ticket.subject}</h1>
              <div className="text-xs mt-2" style={{ color: 'var(--text-muted)' }}>
                ایجاد: {ticket.created_by_email} ({AUTHOR_LABELS[ticket.created_by_type] || ticket.created_by_type})
                {' · '}
                {new Date(ticket.created_at).toLocaleString('fa-IR')}
              </div>
            </div>
          </div>

          <div
            className="p-4 rounded-lg mb-4 whitespace-pre-wrap text-sm"
            style={{ background: 'var(--surface-alt)', color: 'var(--text)' }}
          >
            {ticket.body}
          </div>

          <div className="flex gap-2 flex-wrap">
            {ticket.status === 'open' && (
              <button
                onClick={() => setStatus('in_progress')}
                disabled={busy === 'in_progress'}
                className="px-4 py-2 rounded-lg text-sm hover:opacity-90 disabled:opacity-50"
                style={BTN_BRAND}
              >
                {busy === 'in_progress' ? '...' : 'شروع بررسی'}
              </button>
            )}
            {ticket.status === 'in_progress' && (
              <button
                onClick={() => setStatus('closed')}
                disabled={busy === 'closed'}
                className="px-4 py-2 rounded-lg text-sm bg-green-600 hover:bg-green-700 text-white disabled:opacity-50"
              >
                {busy === 'closed' ? '...' : 'بستن تیکت'}
              </button>
            )}
            {ticket.status === 'closed' && (
              <button
                onClick={() => setStatus('open')}
                disabled={busy === 'open'}
                className="px-4 py-2 rounded-lg text-sm bg-amber-600 hover:bg-amber-700 text-white disabled:opacity-50"
              >
                {busy === 'open' ? '...' : 'بازگشایی'}
              </button>
            )}
          </div>
        </div>

        <div className="rounded-xl shadow-sm p-6" style={CARD_STYLE}>
          <h2 className="font-semibold mb-4" style={{ color: 'var(--text)' }}>
            گفتگو ({ticket.messages?.length || 0})
          </h2>

          {(!ticket.messages || ticket.messages.length === 0) ? (
            <div className="text-center py-6 text-sm" style={{ color: 'var(--text-muted)' }}>
              هنوز پیامی ثبت نشده
            </div>
          ) : (
            <div className="space-y-3">
              {ticket.messages.map((m) => (
                <div
                  key={m.id}
                  className="p-3 rounded-lg"
                  style={{
                    background: m.author_type === 'user' ? 'var(--brand-soft)' : 'var(--surface-alt)',
                  }}
                >
                  <div className="flex justify-between items-center mb-1">
                    <div className="flex items-center gap-2">
                      <span className="text-sm font-medium" style={{ color: 'var(--text)' }}>
                        {m.author_email || AUTHOR_LABELS[m.author_type] || '?'}
                      </span>
                      <span className="text-xs px-2 py-0.5 rounded"
                            style={{ background: 'var(--surface)', color: 'var(--text-muted)' }}>
                        {AUTHOR_LABELS[m.author_type] || m.author_type}
                      </span>
                    </div>
                    <span className="text-xs" style={{ color: 'var(--text-muted)' }}>
                      {new Date(m.created_at).toLocaleString('fa-IR')}
                    </span>
                  </div>
                  <div className="text-sm whitespace-pre-wrap" style={{ color: 'var(--text)' }}>
                    {m.body}
                  </div>
                </div>
              ))}
            </div>
          )}

          <form onSubmit={sendReply} className="mt-4 space-y-2">
            <textarea
              placeholder="پاسخ خود را بنویسید..."
              rows="3"
              className="w-full rounded-lg px-3 py-2 text-sm"
              style={INPUT_STYLE}
              value={reply}
              onChange={(e) => setReply(e.target.value)}
            />
            <button
              type="submit"
              disabled={busy === 'reply' || !reply.trim()}
              className="px-4 py-2 rounded-lg text-sm hover:opacity-90 disabled:opacity-50"
              style={BTN_BRAND}
            >
              {busy === 'reply' ? 'در حال ارسال...' : 'ارسال پاسخ'}
            </button>
          </form>
        </div>
      </div>
    </div>
  )
}
