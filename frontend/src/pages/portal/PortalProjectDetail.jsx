import { useEffect, useState } from 'react'
import { useParams, Link, useNavigate } from 'react-router-dom'
import portalApi from '../../api/portalClient'
import { usePortalBranding } from '../../hooks/usePortalBranding'
import PortalDeliveryList from '../../components/portal/PortalDeliveryList'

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

function Card({ children, className = '' }) {
  return (
    <div className={`rounded-xl shadow-sm p-6 ${className}`} style={CARD_STYLE}>
      {children}
    </div>
  )
}

export default function PortalProjectDetail() {
  usePortalBranding()
  const { code } = useParams()
  const navigate = useNavigate()
  const [project, setProject] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [tab, setTab] = useState('overview')

  useEffect(() => {
    portalApi.get(`/portal/projects/${code}/`)
      .then(({ data }) => setProject(data))
      .catch((err) => {
        if (err.response?.status === 401) {
          navigate('/portal/login')
        } else {
          setError('پروژه یافت نشد یا هنوز منتشر نشده')
        }
      })
      .finally(() => setLoading(false))
  }, [code, navigate])

  function logout() {
    localStorage.removeItem('client_access')
    localStorage.removeItem('client_refresh')
    navigate('/portal/login')
  }

  if (loading) {
    return (
      <div dir="rtl" className="p-8 text-center" style={{ color: 'var(--text-muted)' }}>
        در حال بارگذاری...
      </div>
    )
  }

  if (error || !project) {
    return (
      <div dir="rtl" className="p-8 text-center" style={{ color: 'var(--text-muted)' }}>
        <div>{error || 'پروژه یافت نشد'}</div>
        <div className="mt-4">
          <Link to="/portal/projects" className="text-sm" style={{ color: 'var(--brand)' }}>
            بازگشت به لیست
          </Link>
        </div>
      </div>
    )
  }

  const TABS = [
    { key: 'overview', label: 'نمای کلی' },
    { key: 'wbs', label: 'پیشرفت (WBS)' },
    { key: 'procurement', label: `سفارش‌های کلیدی (${project.procurement_count || 0})` },
    { key: 'reports', label: `گزارش‌های ماهانه (${project.reports_count || 0})` },
    { key: 'milestones', label: `مایلستون‌ها (${project.milestones_count || 0})` },
    { key: 'documents', label: `مدارک (${project.documents_client_count || 0})` },
    { key: 'tickets', label: 'تیکت‌ها' },
    { key: 'meetings', label: 'درخواست جلسه' },
    { key: 'delivery', label: `تحویل (${project.delivery_count ?? '…'})` },
  ]

  return (
    <div dir="rtl" className="min-h-screen">
      <header style={{ background: 'var(--brand-solid)' }} className="shadow-sm sticky top-0 z-10">
        <div className="max-w-5xl mx-auto px-4 py-3 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3 min-w-0">
            <Link
              to="/portal/projects"
              className="text-sm hover:opacity-80 whitespace-nowrap"
              style={{ color: 'var(--brand-contrast)' }}
            >
              بازگشت
            </Link>
            <span style={{ color: 'var(--brand-contrast)', opacity: 0.6 }}>/</span>
            <h1
              className="text-lg font-bold truncate"
              style={{ color: 'var(--brand-contrast)' }}
            >
              {project.name}
            </h1>
          </div>
          <button
            onClick={logout}
            className="text-sm px-3 py-1.5 rounded-lg hover:opacity-80 whitespace-nowrap"
            style={{ background: 'rgba(255,255,255,0.15)', color: 'var(--brand-contrast)' }}
          >
            خروج
          </button>
        </div>
      </header>

      <div style={{ background: 'var(--surface)', borderBottom: '1px solid var(--border)' }}>
        <div className="max-w-5xl mx-auto px-4 flex gap-1 overflow-x-auto">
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

      <main className="max-w-5xl mx-auto px-4 py-6">
        {tab === 'overview' && <OverviewTab project={project} />}
        {tab === 'wbs' && <WbsTab code={code} />}
        {tab === 'procurement' && <ProcurementTab code={code} />}
        {tab === 'reports' && <ReportsTab code={code} />}
        {tab === 'milestones' && <MilestonesTab code={code} />}
        {tab === 'documents' && <DocumentsTab code={code} />}
        {tab === 'tickets' && <TicketsTab code={code} />}
        {tab === 'meetings' && <MeetingsTab code={code} />}
        {tab === 'delivery' && <PortalDeliveryList code={code} />}
      </main>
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
            { label: 'مهندسی (E)', value: project.e_progress },
            { label: 'تامین (P)', value: project.p_progress },
            { label: 'ساخت (C)', value: project.c_progress },
            { label: 'مالی (F)', value: project.f_progress },
          ].map(item => (
            <div key={item.label}>
              <div className="text-xs mb-1" style={{ color: 'var(--text-muted)' }}>
                {item.label}
              </div>
              <div className="text-2xl font-bold mb-2">{item.value}%</div>
              <div
                className="w-full rounded-full h-2 overflow-hidden"
                style={{ background: 'var(--surface-alt)' }}
              >
                <div
                  className="h-full"
                  style={{ width: `${item.value}%`, background: 'var(--brand)' }}
                />
              </div>
            </div>
          ))}
        </div>
      </Card>

      <Card>
        <h2 className="text-lg font-semibold mb-4">اطلاعات پروژه</h2>
        <dl className="grid grid-cols-2 gap-4 text-sm">
          <div>
            <dt style={{ color: 'var(--text-muted)' }}>بخش</dt>
            <dd className="font-medium">{project.section || '—'}</dd>
          </div>
          <div>
            <dt style={{ color: 'var(--text-muted)' }}>پیشرفت کلی</dt>
            <dd className="font-medium">{project.overall_progress}%</dd>
          </div>
          <div>
            <dt style={{ color: 'var(--text-muted)' }}>تاریخ شروع</dt>
            <dd className="font-medium">{fmtDate(project.start_date)}</dd>
          </div>
          <div>
            <dt style={{ color: 'var(--text-muted)' }}>تاریخ پایان</dt>
            <dd className="font-medium">{fmtDate(project.end_date)}</dd>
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

const PROCUREMENT_STATUS = {
  not_started: { label: 'شروع نشده', cls: 'bg-gray-100 text-gray-700 dark:bg-gray-800 dark:text-gray-300' },
  po_issued: { label: 'سفارش صادر شده', cls: 'bg-indigo-100 text-indigo-800 dark:bg-indigo-900/40 dark:text-indigo-200' },
  in_production: { label: 'در تولید', cls: 'bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-200' },
  in_transit: { label: 'در حمل', cls: 'bg-blue-100 text-blue-800 dark:bg-blue-900/40 dark:text-blue-200' },
  delivered: { label: 'تحویل شده', cls: 'bg-green-100 text-green-800 dark:bg-green-900/40 dark:text-green-200' },
  delayed: { label: 'تاخیر', cls: 'bg-red-100 text-red-800 dark:bg-red-900/40 dark:text-red-200' },
}

const fmtMonth = (d) => d
  ? new Date(d).toLocaleDateString('fa-IR', { year: 'numeric', month: 'long' })
  : '—'

function WbsTab({ code }) {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    portalApi.get(`/portal/projects/${code}/wbs/`)
      .then(({ data }) => setData(data))
      .catch(() => setData({ items: [], weighted_progress: null }))
      .finally(() => setLoading(false))
  }, [code])

  if (loading) {
    return <div className="p-4" style={{ color: 'var(--text-muted)' }}>در حال بارگذاری...</div>
  }
  const items = data?.items || []
  const weighted = data?.weighted_progress
  const totalWeight = items.reduce((sum, m) => sum + Number(m.weight || 0), 0)

  if (!items.length) {
    return (
      <div className="rounded-xl shadow-sm p-6 text-sm" style={{ ...CARD_STYLE, color: 'var(--text-muted)' }}>
        وزن فازهای WBS هنوز ثبت نشده است.
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <Card>
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="text-xs mb-1" style={{ color: 'var(--text-muted)' }}>
              پیشرفت وزنی پروژه (بر اساس وزن فازهای WBS)
            </div>
            <div className="text-3xl font-bold">
              {weighted == null ? '—' : `${weighted}%`}
            </div>
          </div>
          <div className="text-xs" style={{ color: 'var(--text-muted)' }}>
            مجموع وزن‌ها: {totalWeight}%
          </div>
        </div>
        {weighted != null && (
          <div className="w-full rounded-full h-2.5 overflow-hidden mt-4" style={{ background: 'var(--surface-alt)' }}>
            <div className="h-full" style={{ width: `${Math.min(100, weighted)}%`, background: 'var(--brand)' }} />
          </div>
        )}
      </Card>

      <div className="rounded-xl shadow-sm overflow-hidden" style={CARD_STYLE}>
        <table className="w-full text-sm">
          <thead style={{ background: 'var(--surface-alt)', borderBottom: '1px solid var(--border)' }}>
            <tr>
              <th className="text-right px-4 py-3">فاز</th>
              <th className="text-right px-4 py-3">وزن</th>
              <th className="text-right px-4 py-3">پیشرفت</th>
              <th className="text-right px-4 py-3">سهم در پیشرفت</th>
            </tr>
          </thead>
          <tbody>
            {items.map(m => {
              const w = Number(m.weight || 0)
              const contribution = w * Number(m.progress || 0) / 100
              return (
                <tr key={m.id} style={{ borderBottom: '1px solid var(--border)' }}>
                  <td className="px-4 py-3 font-medium">{m.name}</td>
                  <td className="px-4 py-3 font-semibold" dir="ltr">{w}%</td>
                  <td className="px-4 py-3">
                    <div className="flex items-center gap-2">
                      <div className="w-24 rounded-full h-2" style={{ background: 'var(--surface-alt)' }}>
                        <div
                          className="h-full rounded-full"
                          style={{ width: `${Math.min(100, m.progress)}%`, background: 'var(--brand)' }}
                        />
                      </div>
                      <span className="text-xs">{m.progress}%</span>
                    </div>
                  </td>
                  <td className="px-4 py-3 text-xs" style={{ color: 'var(--text-muted)' }} dir="ltr">
                    {contribution.toFixed(1)}%
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
    </div>
  )
}

function ProcurementTab({ code }) {
  const [items, setItems] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    portalApi.get(`/portal/projects/${code}/procurement/`)
      .then(({ data }) => setItems(Array.isArray(data) ? data : []))
      .catch(() => setItems([]))
      .finally(() => setLoading(false))
  }, [code])

  if (loading) {
    return <div className="p-4" style={{ color: 'var(--text-muted)' }}>در حال بارگذاری...</div>
  }
  if (!items.length) {
    return (
      <div className="rounded-xl shadow-sm p-6 text-sm" style={{ ...CARD_STYLE, color: 'var(--text-muted)' }}>
        سفارش کلیدی ثبت نشده است.
      </div>
    )
  }

  const today = new Date()
  const delivered = items.filter(i => i.status === 'delivered').length
  const delayed = items.filter(i => i.status === 'delayed').length

  return (
    <div className="space-y-4">
      <div className="rounded-xl shadow-sm p-4 text-xs flex flex-wrap gap-4" style={{ ...CARD_STYLE, color: 'var(--text-muted)' }}>
        <span>کل اقلام کلیدی: <b style={{ color: 'var(--text)' }}>{items.length}</b></span>
        <span>تحویل‌شده: <b style={{ color: 'var(--text)' }}>{delivered}</b></span>
        <span>دارای تاخیر: <b style={{ color: 'var(--text)' }}>{delayed}</b></span>
      </div>

      <div className="rounded-xl shadow-sm overflow-x-auto" style={CARD_STYLE}>
        <table className="w-full text-sm">
          <thead style={{ background: 'var(--surface-alt)', borderBottom: '1px solid var(--border)' }}>
            <tr>
              <th className="text-right px-4 py-3">قلم</th>
              <th className="text-right px-4 py-3">فاز</th>
              <th className="text-right px-4 py-3">تاریخ سفارش</th>
              <th className="text-right px-4 py-3">تحویل مورد انتظار</th>
              <th className="text-right px-4 py-3">تحویل واقعی</th>
              <th className="text-right px-4 py-3">وضعیت</th>
            </tr>
          </thead>
          <tbody>
            {items.map(i => {
              const st = PROCUREMENT_STATUS[i.status] || { label: i.status, cls: 'bg-gray-100 text-gray-700' }
              const overdue = i.expected_delivery && !i.actual_delivery &&
                i.status !== 'delivered' && new Date(i.expected_delivery) < today
              return (
                <tr key={i.id} style={{ borderBottom: '1px solid var(--border)' }}>
                  <td className="px-4 py-3">
                    <div className="font-medium">{i.name}</div>
                    {i.description && (
                      <div className="text-xs mt-0.5" style={{ color: 'var(--text-muted)' }}>{i.description}</div>
                    )}
                  </td>
                  <td className="px-4 py-3 text-xs font-mono" dir="ltr" style={{ color: 'var(--text-muted)' }}>
                    {i.wbs_code || '—'}
                  </td>
                  <td className="px-4 py-3 whitespace-nowrap">{fmtDate(i.po_date)}</td>
                  <td className="px-4 py-3 whitespace-nowrap" style={overdue ? { color: '#dc2626', fontWeight: 600 } : undefined}>
                    {fmtDate(i.expected_delivery)}{overdue ? ' (معوق)' : ''}
                  </td>
                  <td className="px-4 py-3 whitespace-nowrap">{fmtDate(i.actual_delivery)}</td>
                  <td className="px-4 py-3">
                    <span className={`text-xs px-2 py-0.5 rounded-full whitespace-nowrap ${st.cls}`}>
                      {st.label}
                    </span>
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
    </div>
  )
}

function ReportsTab({ code }) {
  const [items, setItems] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    portalApi.get(`/portal/projects/${code}/reports/`)
      .then(({ data }) => setItems(Array.isArray(data) ? data : []))
      .catch(() => setItems([]))
      .finally(() => setLoading(false))
  }, [code])

  if (loading) {
    return <div className="p-4" style={{ color: 'var(--text-muted)' }}>در حال بارگذاری...</div>
  }
  if (!items.length) {
    return (
      <div className="rounded-xl shadow-sm p-6 text-sm" style={{ ...CARD_STYLE, color: 'var(--text-muted)' }}>
        گزارش ماهانه‌ای ثبت نشده است.
      </div>
    )
  }

  const chronological = [...items].reverse()

  return (
    <div className="space-y-6">
      <Card>
        <h2 className="text-sm font-semibold mb-4">روند پیشرفت کلی</h2>
        <div className="flex items-end gap-3 h-40 overflow-x-auto">
          {chronological.map(r => (
            <div key={r.id} className="flex flex-col items-center justify-end h-full min-w-[48px] flex-1">
              <span className="text-xs mb-1" style={{ color: 'var(--text-muted)' }}>{r.overall_progress}%</span>
              <div
                className="w-8 rounded-t-md"
                style={{ height: `${Math.max(4, Math.min(100, r.overall_progress))}%`, background: 'var(--brand)' }}
              />
              <span className="text-[11px] mt-1 whitespace-nowrap" style={{ color: 'var(--text-muted)' }}>
                {fmtMonth(r.period)}
              </span>
            </div>
          ))}
        </div>
      </Card>

      <div className="space-y-3">
        {items.map(r => (
          <Card key={r.id}>
            <div className="flex justify-between items-center gap-3 mb-3">
              <h3 className="font-semibold">{fmtMonth(r.period)}</h3>
              <span className="text-xs px-2 py-0.5 rounded-full" style={{ background: 'var(--surface-alt)', color: 'var(--text-muted)' }}>
                پیشرفت کلی: {r.overall_progress}%
              </span>
            </div>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-sm mb-3">
              {[
                { label: 'مهندسی (E)', value: r.e_progress },
                { label: 'تامین (P)', value: r.p_progress },
                { label: 'ساخت (C)', value: r.c_progress },
                { label: 'مالی (F)', value: r.f_progress },
              ].map(item => (
                <div key={item.label} className="rounded-lg p-3" style={{ background: 'var(--surface-alt)' }}>
                  <div className="text-xs mb-1" style={{ color: 'var(--text-muted)' }}>{item.label}</div>
                  <div className="font-semibold">{item.value}%</div>
                </div>
              ))}
            </div>
            {r.narrative && (
              <p className="text-sm whitespace-pre-wrap leading-7">{r.narrative}</p>
            )}
            {r.file && (
              <a
                href={r.file}
                target="_blank"
                rel="noreferrer"
                className="inline-block mt-3 text-sm underline"
                style={{ color: 'var(--brand)' }}
              >
                دانلود فایل گزارش
              </a>
            )}
          </Card>
        ))}
      </div>
    </div>
  )
}

function MilestonesTab({ code }) {
  const [items, setItems] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    portalApi.get(`/portal/projects/${code}/milestones/`)
      .then(({ data }) => setItems(Array.isArray(data) ? data : (data.results || [])))
      .finally(() => setLoading(false))
  }, [code])

  if (loading) {
    return <div className="p-4" style={{ color: 'var(--text-muted)' }}>در حال بارگذاری...</div>
  }
  if (!items.length) {
    return <div className="p-4" style={{ color: 'var(--text-muted)' }}>مایلستونی ثبت نشده</div>
  }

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
                  <div
                    className="w-24 rounded-full h-2"
                    style={{ background: 'var(--surface-alt)' }}
                  >
                    <div
                      className="h-full rounded-full"
                      style={{ width: `${m.progress}%`, background: 'var(--brand)' }}
                    />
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
  const [filters, setFilters] = useState({ discipline: '', type: '' })

  useEffect(() => {
    portalApi.get(`/portal/projects/${code}/documents/`)
      .then(({ data }) => setItems(Array.isArray(data) ? data : (data.results || [])))
      .finally(() => setLoading(false))
  }, [code])

  if (loading) {
    return <div className="p-4" style={{ color: 'var(--text-muted)' }}>در حال بارگذاری...</div>
  }

  const disciplines = [...new Set(items.map(d => d.discipline).filter(Boolean))].sort()
  const types = [...new Set(items.map(d => d.type).filter(Boolean))].sort()

  const filtered = items.filter(d => {
    if (filters.discipline && d.discipline !== filters.discipline) return false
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
            </tr>
          </thead>
          <tbody>
            {filtered.map(d => (
              <tr key={d.id} style={{ borderBottom: '1px solid var(--border)' }}>
                <td className="px-4 py-3 font-mono text-xs" dir="ltr" style={{ color: 'var(--text-muted)' }}>
                  {d.doc_number}
                </td>
                <td className="px-4 py-3">{d.name}</td>
                <td className="px-4 py-3 text-xs" style={{ color: 'var(--text-muted)' }}>
                  {d.discipline}
                </td>
                <td className="px-4 py-3 text-xs" dir="ltr" style={{ color: 'var(--text-muted)' }}>
                  {d.type}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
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
    portalApi.get(`/portal/projects/${code}/tickets/`)
      .then(({ data }) => setItems(Array.isArray(data) ? data : (data.results || [])))
      .finally(() => setLoading(false))
  }

  useEffect(() => {
    let cancelled = false
    portalApi.get(`/portal/projects/${code}/tickets/`)
      .then(({ data }) => {
        if (!cancelled) setItems(Array.isArray(data) ? data : (data.results || []))
      })
      .finally(() => { if (!cancelled) setLoading(false) })
    return () => { cancelled = true }
  }, [code])

  async function submit(e) {
    e.preventDefault()
    if (!form.subject.trim() || !form.body.trim()) return
    setSubmitting(true)
    try {
      await portalApi.post(`/portal/projects/${code}/tickets/`, form)
      setForm({ subject: '', body: '', priority: 'normal' })
      load()
    } catch (err) {
      alert(err.response?.data?.detail || 'خطا در ارسال تیکت')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="space-y-4">
      <form onSubmit={submit} className="rounded-xl shadow-sm p-4 space-y-3" style={CARD_STYLE}>
        <h3 className="text-sm font-medium">ارسال تیکت جدید</h3>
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
                <Link to={`/portal/projects/${code}/tickets/${t.id}`} className="font-medium hover:underline">{t.subject}</Link>
                <span
                  className={`text-xs px-2 py-0.5 rounded-full ${
                    t.status === 'open'
                      ? 'bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-200'
                      : t.status === 'in_progress'
                      ? 'bg-blue-100 text-blue-800 dark:bg-blue-900/40 dark:text-blue-200'
                      : 'bg-green-100 text-green-800 dark:bg-green-900/40 dark:text-green-200'
                  }`}
                >
                  {t.status === 'open' ? 'باز' : t.status === 'in_progress' ? 'در حال بررسی' : 'بسته'}
                </span>
              </div>
              <p className="text-sm whitespace-pre-wrap">{t.body}</p>
              <div className="text-xs mt-2" style={{ color: 'var(--text-muted)' }}>
                {fmtDateTime(t.created_at)}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

function MeetingsTab({ code }) {
  const [items, setItems] = useState([])
  const [loading, setLoading] = useState(true)
  const [form, setForm] = useState({ proposed_date: '', purpose: '' })
  const [submitting, setSubmitting] = useState(false)

  function load() {
    setLoading(true)
    portalApi.get(`/portal/projects/${code}/meeting-requests/`)
      .then(({ data }) => setItems(Array.isArray(data) ? data : (data.results || [])))
      .finally(() => setLoading(false))
  }

  useEffect(() => {
    let cancelled = false
    portalApi.get(`/portal/projects/${code}/meeting-requests/`)
      .then(({ data }) => {
        if (!cancelled) setItems(Array.isArray(data) ? data : (data.results || []))
      })
      .finally(() => { if (!cancelled) setLoading(false) })
    return () => { cancelled = true }
  }, [code])

  async function submit(e) {
    e.preventDefault()
    if (!form.proposed_date || !form.purpose.trim()) return
    setSubmitting(true)
    try {
      await portalApi.post(`/portal/projects/${code}/meeting-requests/`, form)
      setForm({ proposed_date: '', purpose: '' })
      load()
    } catch (err) {
      alert(err.response?.data?.detail || 'خطا در ارسال درخواست')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="space-y-4">
      <form onSubmit={submit} className="rounded-xl shadow-sm p-4 space-y-3" style={CARD_STYLE}>
        <h3 className="text-sm font-medium">درخواست جلسه جدید</h3>
        <input
          type="datetime-local"
          className="w-full rounded-lg px-3 py-2 text-sm"
          style={INPUT_STYLE}
          value={form.proposed_date}
          onChange={e => setForm(f => ({ ...f, proposed_date: e.target.value }))}
        />
        <textarea
          placeholder="هدف جلسه"
          rows="3"
          className="w-full rounded-lg px-3 py-2 text-sm"
          style={INPUT_STYLE}
          value={form.purpose}
          onChange={e => setForm(f => ({ ...f, purpose: e.target.value }))}
        />
        <button
          type="submit"
          disabled={submitting}
          className="px-4 py-1.5 rounded-lg text-sm disabled:opacity-50 hover:opacity-90"
          style={BTN_BRAND}
        >
          {submitting ? 'در حال ارسال...' : 'ارسال درخواست'}
        </button>
      </form>

      {loading ? (
        <div className="p-4" style={{ color: 'var(--text-muted)' }}>در حال بارگذاری...</div>
      ) : !items.length ? (
        <div className="p-4" style={{ color: 'var(--text-muted)' }}>درخواستی ثبت نشده</div>
      ) : (
        <div className="space-y-2">
          {items.map(m => (
            <div key={m.id} className="rounded-xl shadow-sm p-4" style={CARD_STYLE}>
              <div className="flex justify-between mb-2">
                <span className="text-sm font-medium">{fmtDateTime(m.proposed_date)}</span>
                <span
                  className={`text-xs px-2 py-0.5 rounded-full ${
                    m.status === 'pending'
                      ? 'bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-200'
                      : m.status === 'approved'
                      ? 'bg-green-100 text-green-800 dark:bg-green-900/40 dark:text-green-200'
                      : 'bg-red-100 text-red-800 dark:bg-red-900/40 dark:text-red-200'
                  }`}
                >
                  {m.status === 'pending' ? 'در انتظار' : m.status === 'approved' ? 'تایید شده' : 'رد شده'}
                </span>
              </div>
              <p className="text-sm whitespace-pre-wrap">{m.purpose}</p>
              {m.response_note && (
                <div className="mt-2 text-xs" style={{ color: 'var(--text-muted)' }}>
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
