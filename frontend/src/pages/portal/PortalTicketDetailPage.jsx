import { useEffect, useState } from 'react'
import { useParams, Link, useNavigate } from 'react-router-dom'
import portalApi from '../../api/portalClient'
import { usePortalBranding } from '../../hooks/usePortalBranding'

const STATUS_LABELS = { open: 'باز', in_progress: 'در حال بررسی', closed: 'بسته' }
const STATUS_STYLE = {
  open: 'bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-200',
  in_progress: 'bg-blue-100 text-blue-800 dark:bg-blue-900/40 dark:text-blue-200',
  closed: 'bg-green-100 text-green-800 dark:bg-green-900/40 dark:text-green-200',
}
const AUTHOR_LABELS = { user: 'پشتیبانی', client: 'شما', unknown: 'نامعلوم' }

const CARD_STYLE = { background: 'var(--surface)', border: '1px solid var(--border)' }
const INPUT_STYLE = { background: 'var(--surface-alt)', color: 'var(--text)', border: '1px solid var(--border)' }
const BTN_BRAND = { background: 'var(--brand)', color: 'var(--brand-contrast)' }

export default function PortalTicketDetailPage() {
  usePortalBranding()
  const { code, id } = useParams()
  const navigate = useNavigate()
  const [ticket, setTicket] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [reply, setReply] = useState('')
  const [busy, setBusy] = useState('')

  async function load() {
    setLoading(true)
    setError('')
    try {
      const { data } = await portalApi.get(`/portal/projects/${code}/tickets/${id}/`)
      setTicket(data)
    } catch (err) {
      if (err.response?.status === 401) {
        navigate('/portal/login')
      } else if (err.response?.status === 404) {
        setError('تیکت یافت نشد')
      } else {
        setError('خطا در بارگذاری تیکت')
      }
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load() }, [code, id])

  async function sendReply(e) {
    e.preventDefault()
    if (!reply.trim()) return
    setBusy('reply')
    try {
      await portalApi.post(`/portal/projects/${code}/tickets/${id}/messages/`, { body: reply })
      setReply('')
      await load()
    } catch (err) {
      alert(err.response?.data?.detail || 'خطا در ارسال پاسخ')
    } finally {
      setBusy('')
    }
  }

  async function reopen() {
    setBusy('reopen')
    try {
      await portalApi.post(`/portal/projects/${code}/tickets/${id}/reopen/`)
      await load()
    } catch (err) {
      alert(err.response?.data?.detail || 'خطا در بازگشایی')
    } finally {
      setBusy('')
    }
  }

  if (loading) {
    return (
      <div dir="rtl" className="min-h-screen p-6" style={{ background: 'var(--surface-alt)' }}>
        <div className="text-center py-8" style={{ color: 'var(--text-muted)' }}>در حال بارگذاری...</div>
      </div>
    )
  }

  if (error || !ticket) {
    return (
      <div dir="rtl" className="min-h-screen p-6" style={{ background: 'var(--surface-alt)' }}>
        <div className="max-w-3xl mx-auto">
          <div className="p-4 rounded-lg bg-red-50 text-red-700 dark:bg-red-900/20 dark:text-red-300 mb-4">
            {error || 'تیکت یافت نشد'}
          </div>
          <Link
            to={`/portal/projects/${code}`}
            className="text-sm hover:underline"
            style={{ color: 'var(--brand)' }}
          >
            بازگشت به پروژه
          </Link>
        </div>
      </div>
    )
  }

  return (
    <div dir="rtl" className="min-h-screen p-6" style={{ background: 'var(--surface-alt)' }}>
      <div className="max-w-3xl mx-auto space-y-4">
        <Link
          to={`/portal/projects/${code}`}
          className="text-sm hover:underline inline-block"
          style={{ color: 'var(--brand)' }}
        >
          ← بازگشت به پروژه
        </Link>

        <div className="rounded-xl shadow-sm p-6" style={CARD_STYLE}>
          <div className="flex items-center gap-2 mb-2 flex-wrap">
            <span className="text-xs font-mono" style={{ color: 'var(--text-muted)' }}>#{ticket.id}</span>
            <span className={`text-xs px-2 py-0.5 rounded-full ${STATUS_STYLE[ticket.status] || ''}`}>
              {STATUS_LABELS[ticket.status] || ticket.status}
            </span>
          </div>
          <h1 className="text-xl font-bold mb-2" style={{ color: 'var(--text)' }}>{ticket.subject}</h1>
          <div className="text-xs mb-4" style={{ color: 'var(--text-muted)' }}>
            {new Date(ticket.created_at).toLocaleString('fa-IR')}
          </div>

          <div
            className="p-4 rounded-lg whitespace-pre-wrap text-sm"
            style={{ background: 'var(--surface-alt)', color: 'var(--text)' }}
          >
            {ticket.body}
          </div>

          {ticket.status === 'closed' && (
            <div className="mt-4">
              <button
                onClick={reopen}
                disabled={busy === 'reopen'}
                className="px-4 py-2 rounded-lg text-sm bg-amber-600 hover:bg-amber-700 text-white disabled:opacity-50"
              >
                {busy === 'reopen' ? '...' : 'بازگشایی مجدد'}
              </button>
            </div>
          )}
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
                    background: m.author_type === 'client' ? 'var(--brand-soft)' : 'var(--surface-alt)',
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
