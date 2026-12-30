import { useEffect, useState } from 'react'
import { useParams, Link } from 'react-router-dom'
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

const ACTION_LABELS = {
  submit: 'ارسال',
  approve_pm: 'تایید مدیر پروژه',
  reject_pm: 'رد مدیر پروژه',
  approve_pmo: 'تایید PMO',
  reject_pmo: 'رد PMO',
  publish: 'انتشار',
}

const fmtDate = (d) => d ? new Date(d).toLocaleDateString('fa-IR') : '—'
const fmtDateTime = (d) => d ? new Date(d).toLocaleString('fa-IR') : '—'

const CARD_STYLE = {
  background: 'var(--surface)',
  border: '1px solid var(--border)',
}

const INPUT_STYLE = {
  background: 'var(--surface-alt)',
  color: 'var(--text)',
  border: '1px solid var(--border)',
}

const BTN_BRAND = {
  background: 'var(--brand)',
  color: 'var(--brand-contrast)',
}

export default function ProjectDetail() {
  const { code } = useParams()
  const [project, setProject] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [tab, setTab] = useState('overview')
  const [refreshKey, setRefreshKey] = useState(0)

  useEffect(() => {
    setLoading(true)
    setError('')
    api.get(`/projects/${code}/`)
      .then(({ data }) => setProject(data))
      .catch(() => setError('پروژه یافت نشد'))
      .finally(() => setLoading(false))
  }, [code, refreshKey])

  if (loading) return <div dir="rtl" className="p-8 text-center">در حال بارگذاری...</div>
  if (error) return <div dir="rtl" className="p-8 text-red-700 dark:text-red-300">{error}</div>
  if (!project) return null

  const TABS = [
    { key: 'overview', label: 'نمای کلی' },
    { key: 'milestones', label: `مایلستون‌ها (${project.milestones_count || 0})` },
    { key: 'documents', label: `مدارک (${project.documents_count || 0})` },
    { key: 'payments', label: `پرداخت‌ها (${project.payments_count || 0})` },
    { key: 'tickets', label: `تیکت‌ها (${project.tickets_count || 0})` },
    { key: 'meetings', label: `درخواست جلسه (${project.meeting_requests_count || 0})` },
    { key: 'workflow', label: 'گردش کار' },
  ]

  return (
    <div dir="rtl" className="">
      <header className="flex justify-between items-center sticky top-0 z-10 py-3"
              style={{ background: 'var(--surface-alt)' }}>
        <div className="flex items-center gap-3 min-w-0">
          <Link
            to="/projects"
            className="px-3 py-1.5 rounded-lg border text-sm"
            style={{ borderColor: 'var(--border)', color: 'var(--text)' }}
          >
            بازگشت
          </Link>
          <h1 className="text-xl font-bold truncate" style={{ color: 'var(--text)' }}>{project.name}</h1>
          <span className="text-xs font-mono" dir="ltr" style={{ color: 'var(--text-muted)' }}>
            {project.code}
          </span>
        </div>
        <span className={`text-xs px-3 py-1 rounded-full ${STATUS_COLORS[project.status] || ''}`}>
          {STATUS_LABELS[project.status] || project.status}
        </span>
      </header>

      <div style={{ background: 'var(--surface)', borderBottom: '1px solid var(--border)' }}>
        <div className="max-w-7xl mx-auto px-4 flex gap-1 overflow-x-auto">
          {TABS.map(t => (
            <button
              key={t.key}
              onClick={() => setTab(t.key)}
              className="px-4 py-3 text-sm border-b-2 transition-colors whitespace-nowrap"
              style={{
                borderColor: tab === t.key ? 'var(--brand)' : 'transparent',
                color: tab === t.key ? 'var(--brand)' : 'var(--text-muted)',
                fontWeight: tab === t.key ? 600 : 400,
              }}
            >
              {t.label}
            </button>
          ))}
        </div>
      </div>

      <main className="max-w-7xl mx-auto px-4 py-6">
        {tab === 'overview' && <OverviewTab project={project} />}
        {tab === 'milestones' && <MilestonesTab code={code} />}
        {tab === 'documents' && <DocumentsTab code={code} />}
        {tab === 'payments' && <PaymentsTab code={code} />}
        {tab === 'tickets' && <TicketsTab code={code} />}
        {tab === 'meetings' && <MeetingRequestsTab code={code} />}
        {tab === 'workflow' && <WorkflowTab code={code} onRefresh={() => setRefreshKey(k => k + 1)} />}
      </main>
    </div>
  )
}

function Card({ children }) {
  return (
    <div className="rounded-xl shadow-sm p-6" style={CARD_STYLE}>
      {children}
    </div>
  )
}

function OverviewTab({ project }) {
  return (
    <div className="space-y-6">
      <Card>
        <h2 className="text-lg font-semibold mb-4">پیشرفت EPC-F</h2>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {[
            { label: 'مهندسی (E)', value: project.e_progress, cls: 'bg-blue-500' },
            { label: 'تامین (P)', value: project.p_progress, cls: 'bg-purple-500' },
            { label: 'ساخت (C)', value: project.c_progress, cls: 'bg-orange-500' },
            { label: 'مالی (F)', value: project.f_progress, cls: 'bg-green-500' },
          ].map(item => (
            <div key={item.label}>
              <div className="text-xs mb-1" style={{ color: 'var(--text-muted)' }}>{item.label}</div>
              <div className="text-2xl font-bold mb-2">{item.value}%</div>
              <div className="w-full rounded-full h-2 overflow-hidden" style={{ background: 'var(--surface-alt)' }}>
                <div className={`h-full ${item.cls}`} style={{ width: `${item.value}%` }} />
              </div>
            </div>
          ))}
        </div>
      </Card>

      <Card>
        <h2 className="text-lg font-semibold mb-4">اطلاعات پروژه</h2>
        <dl className="grid grid-cols-2 gap-4 text-sm">
          <div>
            <dt style={{ color: 'var(--text-muted)' }}>کارفرما</dt>
            <dd className="font-medium">{project.client_name || '—'}</dd>
          </div>
          <div>
            <dt style={{ color: 'var(--text-muted)' }}>بخش</dt>
            <dd className="font-medium">{project.section || '—'}</dd>
          </div>
          <div>
            <dt style={{ color: 'var(--text-muted)' }}>بودجه</dt>
            <dd className="font-medium" dir="ltr">
              {project.budget ? `${Number(project.budget).toLocaleString()} ${project.currency}` : '—'}
            </dd>
          </div>
          <div>
            <dt style={{ color: 'var(--text-muted)' }}>تاریخ شروع</dt>
            <dd className="font-medium">{fmtDate(project.start_date)}</dd>
          </div>
          <div>
            <dt style={{ color: 'var(--text-muted)' }}>تاریخ پایان</dt>
            <dd className="font-medium">{fmtDate(project.end_date)}</dd>
          </div>
          <div>
            <dt style={{ color: 'var(--text-muted)' }}>پیشرفت کلی</dt>
            <dd className="font-medium">{project.overall_progress}%</dd>
          </div>
        </dl>
        {project.description && (
          <div className="mt-4 pt-4" style={{ borderTop: '1px solid var(--border)' }}>
            <dt className="text-sm mb-1" style={{ color: 'var(--text-muted)' }}>توضیحات</dt>
            <dd className="text-sm">{project.description}</dd>
          </div>
        )}
      </Card>
    </div>
  )
}

function MilestonesTab({ code }) {
  const [items, setItems] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    api.get(`/projects/${code}/milestones/`)
      .then(({ data }) => setItems(Array.isArray(data) ? data : (data.results || [])))
      .finally(() => setLoading(false))
  }, [code])

  if (loading) return <div className="p-4" style={{ color: 'var(--text-muted)' }}>در حال بارگذاری...</div>
  if (!items.length) return <div className="p-4" style={{ color: 'var(--text-muted)' }}>مایلستونی ثبت نشده</div>

  return (
    <div className="rounded-xl shadow-sm overflow-hidden" style={CARD_STYLE}>
      <table className="w-full text-sm">
        <thead style={{ background: 'var(--surface-alt)', borderBottom: '1px solid var(--border)' }}>
          <tr>
            <th className="text-right px-4 py-3">نام</th>
            <th className="text-right px-4 py-3">سررسید</th>
            <th className="text-right px-4 py-3">تکمیل</th>
            <th className="text-right px-4 py-3">پیشرفت</th>
          </tr>
        </thead>
        <tbody>
          {items.map(m => (
            <tr key={m.id} style={{ borderBottom: '1px solid var(--border)' }}>
              <td className="px-4 py-3 font-medium">{m.name}</td>
              <td className="px-4 py-3">{fmtDate(m.due_date)}</td>
              <td className="px-4 py-3">{fmtDate(m.completed_at)}</td>
              <td className="px-4 py-3">
                <div className="flex items-center gap-2">
                  <div className="w-24 rounded-full h-2" style={{ background: 'var(--surface-alt)' }}>
                    <div className="h-full rounded-full" style={{ width: `${m.progress}%`, background: 'var(--brand)' }} />
                  </div>
                  <span className="text-xs">{m.progress}%</span>
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function DocumentsTab({ code }) {
  const [items, setItems] = useState([])
  const [loading, setLoading] = useState(true)
  const [filters, setFilters] = useState({ discipline: '', visibility: '', type: '' })

  useEffect(() => {
    api.get(`/projects/${code}/documents/`)
      .then(({ data }) => setItems(Array.isArray(data) ? data : (data.results || [])))
      .finally(() => setLoading(false))
  }, [code])

  if (loading) return <div className="p-4" style={{ color: 'var(--text-muted)' }}>در حال بارگذاری...</div>

  const disciplines = [...new Set(items.map(d => d.discipline).filter(Boolean))].sort()
  const types = [...new Set(items.map(d => d.type).filter(Boolean))].sort()

  const filtered = items.filter(d => {
    if (filters.discipline && d.discipline !== filters.discipline) return false
    if (filters.visibility && d.visibility !== filters.visibility) return false
    if (filters.type && d.type !== filters.type) return false
    return true
  })

  return (
    <div className="space-y-4">
      <div
        className="rounded-xl shadow-sm p-4 flex flex-wrap gap-3 items-center"
        style={CARD_STYLE}
      >
        <select
          className="rounded-lg px-3 py-1.5 text-sm"
          style={INPUT_STYLE}
          value={filters.discipline}
          onChange={e => setFilters(f => ({ ...f, discipline: e.target.value }))}
        >
          <option value="">همه رشته‌ها</option>
          {disciplines.map(d => <option key={d} value={d}>{d}</option>)}
        </select>
        <select
          className="rounded-lg px-3 py-1.5 text-sm"
          style={INPUT_STYLE}
          value={filters.visibility}
          onChange={e => setFilters(f => ({ ...f, visibility: e.target.value }))}
        >
          <option value="">همه</option>
          <option value="client">قابل مشاهده کارفرما</option>
          <option value="internal">داخلی</option>
        </select>
        <select
          className="rounded-lg px-3 py-1.5 text-sm"
          style={INPUT_STYLE}
          value={filters.type}
          onChange={e => setFilters(f => ({ ...f, type: e.target.value }))}
        >
          <option value="">همه انواع</option>
          {types.map(t => <option key={t} value={t}>{t}</option>)}
        </select>
        <span className="text-xs self-center" style={{ color: 'var(--text-muted)' }}>
          {filtered.length} از {items.length}
        </span>
      </div>

      <div className="rounded-xl shadow-sm overflow-hidden" style={CARD_STYLE}>
        <table className="w-full text-sm">
          <thead style={{ background: 'var(--surface-alt)', borderBottom: '1px solid var(--border)' }}>
            <tr>
              <th className="text-right px-4 py-3">شماره</th>
              <th className="text-right px-4 py-3">عنوان</th>
              <th className="text-right px-4 py-3">رشته</th>
              <th className="text-right px-4 py-3">نوع</th>
              <th className="text-right px-4 py-3">نمایش</th>
            </tr>
          </thead>
          <tbody>
            {filtered.map(d => (
              <tr key={d.id} style={{ borderBottom: '1px solid var(--border)' }}>
                <td className="px-4 py-3 font-mono text-xs" dir="ltr" style={{ color: 'var(--text-muted)' }}>{d.doc_number}</td>
                <td className="px-4 py-3">{d.name}</td>
                <td className="px-4 py-3 text-xs" style={{ color: 'var(--text-muted)' }}>{d.discipline}</td>
                <td className="px-4 py-3 text-xs" dir="ltr" style={{ color: 'var(--text-muted)' }}>{d.type}</td>
                <td className="px-4 py-3">
                  <span className={`text-xs px-2 py-0.5 rounded-full ${
                    d.visibility === 'client'
                      ? 'bg-green-100 text-green-800 dark:bg-green-900/40 dark:text-green-200'
                      : 'bg-slate-100 text-slate-700 dark:bg-slate-700 dark:text-slate-200'
                  }`}>
                    {d.visibility === 'client' ? 'کارفرما' : 'داخلی'}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

function PaymentsTab({ code }) {
  const [items, setItems] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    api.get(`/projects/${code}/payments/`)
      .then(({ data }) => setItems(Array.isArray(data) ? data : (data.results || [])))
      .finally(() => setLoading(false))
  }, [code])

  if (loading) return <div className="p-4" style={{ color: 'var(--text-muted)' }}>در حال بارگذاری...</div>
  if (!items.length) return <div className="p-4" style={{ color: 'var(--text-muted)' }}>پرداختی ثبت نشده</div>

  return (
    <div className="rounded-xl shadow-sm overflow-hidden" style={CARD_STYLE}>
      <table className="w-full text-sm">
        <thead style={{ background: 'var(--surface-alt)', borderBottom: '1px solid var(--border)' }}>
          <tr>
            <th className="text-right px-4 py-3">مبلغ</th>
            <th className="text-right px-4 py-3">مایلستون</th>
            <th className="text-right px-4 py-3">سررسید</th>
            <th className="text-right px-4 py-3">فاکتور</th>
            <th className="text-right px-4 py-3">وضعیت</th>
          </tr>
        </thead>
        <tbody>
          {items.map(p => (
            <tr key={p.id} style={{ borderBottom: '1px solid var(--border)' }}>
              <td className="px-4 py-3 font-mono" dir="ltr">
                {Number(p.amount).toLocaleString()} {p.currency}
              </td>
              <td className="px-4 py-3">{p.milestone_name || '—'}</td>
              <td className="px-4 py-3">{fmtDate(p.due_date)}</td>
              <td className="px-4 py-3 font-mono text-xs" dir="ltr" style={{ color: 'var(--text-muted)' }}>{p.invoice_no || '—'}</td>
              <td className="px-4 py-3">
                <span className={`text-xs px-2 py-0.5 rounded-full ${
                  p.status === 'paid'
                    ? 'bg-green-100 text-green-800 dark:bg-green-900/40 dark:text-green-200'
                    : p.status === 'overdue'
                    ? 'bg-red-100 text-red-800 dark:bg-red-900/40 dark:text-red-200'
                    : 'bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-200'
                }`}>
                  {p.status === 'paid' ? 'پرداخت شده' : p.status === 'overdue' ? 'معوق' : 'در انتظار'}
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function TicketsTab({ code }) {
  const [items, setItems] = useState([])
  const [loading, setLoading] = useState(true)
  const [form, setForm] = useState({ subject: '', body: '', priority: 'normal' })
  const [submitting, setSubmitting] = useState(false)

  function load() {
    setLoading(true)
    api.get(`/projects/${code}/tickets/`)
      .then(({ data }) => setItems(Array.isArray(data) ? data : (data.results || [])))
      .finally(() => setLoading(false))
  }

  useEffect(() => { load() }, [code])

  async function submit(e) {
    e.preventDefault()
    if (!form.subject.trim() || !form.body.trim()) return
    setSubmitting(true)
    try {
      await api.post(`/projects/${code}/tickets/`, form)
      setForm({ subject: '', body: '', priority: 'normal' })
      load()
    } catch (err) {
      alert(err.response?.data?.detail || 'خطا')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="space-y-4">
      <form onSubmit={submit} className="rounded-xl shadow-sm p-4 space-y-3" style={CARD_STYLE}>
        <h3 className="text-sm font-medium">ایجاد تیکت جدید</h3>
        <input
          type="text"
          placeholder="موضوع"
          className="w-full rounded-lg px-3 py-2 text-sm"
          style={INPUT_STYLE}
          value={form.subject}
          onChange={e => setForm(f => ({ ...f, subject: e.target.value }))}
        />
        <textarea
          placeholder="متن پیام"
          rows="3"
          className="w-full rounded-lg px-3 py-2 text-sm"
          style={INPUT_STYLE}
          value={form.body}
          onChange={e => setForm(f => ({ ...f, body: e.target.value }))}
        />
        <div className="flex gap-3 items-center">
          <select
            className="rounded-lg px-3 py-1.5 text-sm"
            style={INPUT_STYLE}
            value={form.priority}
            onChange={e => setForm(f => ({ ...f, priority: e.target.value }))}
          >
            <option value="low">کم</option>
            <option value="normal">عادی</option>
            <option value="high">فوری</option>
          </select>
          <button
            type="submit"
            disabled={submitting}
            className="px-4 py-1.5 rounded-lg text-sm disabled:opacity-50 hover:opacity-90"
            style={BTN_BRAND}
          >
            {submitting ? 'در حال ارسال...' : 'ارسال'}
          </button>
        </div>
      </form>

      {loading ? (
        <div className="p-4" style={{ color: 'var(--text-muted)' }}>در حال بارگذاری...</div>
      ) : !items.length ? (
        <div className="p-4" style={{ color: 'var(--text-muted)' }}>تیکتی ثبت نشده</div>
      ) : (
        <div className="space-y-2">
          {items.map(t => (
            <div key={t.id} className="rounded-xl shadow-sm p-4" style={CARD_STYLE}>
              <div className="flex justify-between mb-2">
                <Link to={`/tickets/${t.id}`} className="font-medium hover:underline">{t.subject}</Link>
                <span className={`text-xs px-2 py-0.5 rounded-full ${
                  t.status === 'open'
                    ? 'bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-200'
                    : t.status === 'in_progress'
                    ? 'bg-blue-100 text-blue-800 dark:bg-blue-900/40 dark:text-blue-200'
                    : 'bg-green-100 text-green-800 dark:bg-green-900/40 dark:text-green-200'
                }`}>
                  {t.status === 'open' ? 'باز' : t.status === 'in_progress' ? 'در حال بررسی' : 'بسته'}
                </span>
              </div>
              <p className="text-sm whitespace-pre-wrap">{t.body}</p>
              <div className="text-xs mt-2" style={{ color: 'var(--text-muted)' }}>
                {t.source === 'client' ? 'کارفرما' : 'داخلی'} — {fmtDateTime(t.created_at)}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

function WorkflowTab({ code, onRefresh }) {
  const [actions, setActions] = useState([])
  const [logs, setLogs] = useState([])
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState('')

  function load() {
    setLoading(true)
    Promise.all([
      api.get(`/projects/${code}/available-actions/`),
      api.get(`/projects/${code}/workflow-logs/`),
    ]).then(([aRes, lRes]) => {
      setActions(aRes.data.actions || [])
      setLogs(Array.isArray(lRes.data) ? lRes.data : (lRes.data.results || []))
    }).finally(() => setLoading(false))
  }

  useEffect(() => { load() }, [code])

  async function doAction(action) {
    let reason = ''
    if (action.startsWith('reject')) {
      reason = prompt('دلیل رد (اجباری):') || ''
      if (!reason.trim()) {
        alert('برای رد، وارد کردن دلیل الزامی است')
        return
      }
    }
    setBusy(action)
    try {
      await api.post(`/projects/${code}/transition/`, { action, reason })
      load()
      if (onRefresh) onRefresh()
    } catch (err) {
      alert(err.response?.data?.detail || 'خطا در اجرای عملیات')
    } finally {
      setBusy('')
    }
  }

  function actionBtnClass(a) {
    if (a.startsWith('reject')) return 'bg-red-600 hover:bg-red-700 text-white'
    if (a === 'publish') return 'bg-green-600 hover:bg-green-700 text-white'
    return ''
  }

  if (loading) return <div className="p-4" style={{ color: 'var(--text-muted)' }}>در حال بارگذاری...</div>

  return (
    <div className="space-y-6">
      <Card>
        <h3 className="font-semibold mb-3">اقدامات در دسترس</h3>
        {actions.length === 0 ? (
          <p className="text-sm" style={{ color: 'var(--text-muted)' }}>
            برای این کاربر و این وضعیت، اقدامی در دسترس نیست
          </p>
        ) : (
          <div className="flex flex-wrap gap-2">
            {actions.map(a => {
              const isBrand = !a.startsWith('reject') && a !== 'publish'
              return (
                <button
                  key={a}
                  onClick={() => doAction(a)}
                  disabled={busy === a}
                  className={`px-4 py-2 rounded-lg text-sm disabled:opacity-50 ${actionBtnClass(a)}`}
                  style={isBrand ? BTN_BRAND : undefined}
                >
                  {busy === a ? '...' : ACTION_LABELS[a] || a}
                </button>
              )
            })}
          </div>
        )}
      </Card>

      <Card>
        <h3 className="font-semibold mb-3">تاریخچه ({logs.length})</h3>
        {logs.length === 0 ? (
          <p className="text-sm" style={{ color: 'var(--text-muted)' }}>هنوز انتقالی ثبت نشده</p>
        ) : (
          <table className="w-full text-sm">
            <thead style={{ background: 'var(--surface-alt)', borderBottom: '1px solid var(--border)' }}>
              <tr>
                <th className="text-right px-3 py-2">اقدام</th>
                <th className="text-right px-3 py-2">از به</th>
                <th className="text-right px-3 py-2">کاربر</th>
                <th className="text-right px-3 py-2">دلیل</th>
                <th className="text-right px-3 py-2">زمان</th>
              </tr>
            </thead>
            <tbody>
              {logs.map(l => (
                <tr key={l.id} style={{ borderBottom: '1px solid var(--border)' }}>
                  <td className="px-3 py-2">{ACTION_LABELS[l.action] || l.action}</td>
                  <td className="px-3 py-2 text-xs">
                    {STATUS_LABELS[l.from_state]} به {STATUS_LABELS[l.to_state]}
                  </td>
                  <td className="px-3 py-2 text-xs" dir="ltr">{l.actor_email}</td>
                  <td className="px-3 py-2 text-xs">{l.reason || '—'}</td>
                  <td className="px-3 py-2 text-xs" style={{ color: 'var(--text-muted)' }}>{fmtDateTime(l.created_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>
    </div>
  )
}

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
            <div className="mt-2 text-xs" style={{ color: 'var(--text-muted)' }}>
              پاسخ: {m.response_note}
            </div>
          )}
        </div>
      ))}
    </div>
  )
}
