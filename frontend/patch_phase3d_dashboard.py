"""
Phase 3-D: Dashboard improvements.
  - Backend: TicketSerializer + project_code
  - LeadsTable dark mode fix (CSS vars)
  - QuickLinks: add /projects + /tickets
  - TicketsWidget (new)
  - TicketsPage (new)
  - Dashboard: KPI open tickets + widget + grid
  - App.jsx: /tickets route
Run from: D:\\solset-ir\\source\\frontend
    ..\\backend\\.venv\\Scripts\\python.exe patch_phase3d_dashboard.py
"""
from pathlib import Path

ROOT = Path.cwd()                # D:\solset-ir\source\frontend
FE = ROOT / "src"
BACKEND = ROOT.parent / "backend"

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
print("PHASE 3-D PATCH")
print("=" * 60)
print()

# ---- 1. Backend: TicketSerializer + project_code ----
print("[1] backend TicketSerializer:")
patch_file(
    BACKEND / "apps" / "projects" / "serializers.py",
    '''class TicketSerializer(serializers.ModelSerializer):
    created_by_email = serializers.SerializerMethodField()
    created_by_type = serializers.SerializerMethodField()
    messages = TicketMessageSerializer(many=True, read_only=True)

    class Meta:
        model = Ticket
        fields = (
            "id", "source", "subject", "body",
            "status", "priority",
            "created_by_email", "created_by_type", "created_at", "updated_at",
            "messages",
        )''',
    '''class TicketSerializer(serializers.ModelSerializer):
    project_code = serializers.CharField(source="project.code", read_only=True)
    created_by_email = serializers.SerializerMethodField()
    created_by_type = serializers.SerializerMethodField()
    messages = TicketMessageSerializer(many=True, read_only=True)

    class Meta:
        model = Ticket
        fields = (
            "id", "project_code", "source", "subject", "body",
            "status", "priority",
            "created_by_email", "created_by_type", "created_at", "updated_at",
            "messages",
        )''',
    "TicketSerializer + project_code",
)

# ---- 2. LeadsTable.jsx ----
print()
print("[2] frontend LeadsTable.jsx (CSS vars + dark mode):")

NEW_LEADS_TABLE = r'''import { Link } from 'react-router-dom'

const STATUS_LABEL = {
  new: 'جدید',
  contacted: 'تماس گرفته',
  qualified: 'واجد شرایط',
  lost: 'از دست رفته',
}

const STATUS_STYLE = {
  new: 'bg-blue-100 text-blue-800 dark:bg-blue-900/40 dark:text-blue-200',
  contacted: 'bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-200',
  qualified: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-200',
  lost: 'bg-red-100 text-red-800 dark:bg-red-900/40 dark:text-red-200',
}

const CARD_STYLE = {
  background: 'var(--surface)',
  border: '1px solid var(--border)',
}

export default function LeadsTable({ leads }) {
  return (
    <div className="rounded-2xl shadow-sm overflow-hidden" style={CARD_STYLE}>
      <div
        className="px-5 py-4 flex justify-between items-center"
        style={{ borderBottom: '1px solid var(--border)' }}
      >
        <h2 className="font-bold" style={{ color: 'var(--text)' }}>
          سرنخ‌های اخیر
        </h2>
        <Link
          to="/"
          className="text-xs hover:opacity-80"
          style={{ color: 'var(--text-muted)' }}
        >
          مشاهده همه
        </Link>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead style={{ background: 'var(--surface-alt)' }}>
            <tr>
              <th className="text-right px-4 py-3 font-medium" style={{ color: 'var(--text-muted)' }}>کد</th>
              <th className="text-right px-4 py-3 font-medium" style={{ color: 'var(--text-muted)' }}>عنوان</th>
              <th className="text-right px-4 py-3 font-medium" style={{ color: 'var(--text-muted)' }}>تماس</th>
              <th className="text-right px-4 py-3 font-medium" style={{ color: 'var(--text-muted)' }}>وضعیت</th>
              <th className="text-right px-4 py-3 font-medium" style={{ color: 'var(--text-muted)' }}>پیشرفت</th>
              <th className="text-right px-4 py-3 font-medium" style={{ color: 'var(--text-muted)' }}>تاریخ</th>
            </tr>
          </thead>
          <tbody>
            {leads.map((l) => (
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
                  <span className={`px-2 py-1 rounded text-xs ${STATUS_STYLE[l.status] || 'bg-slate-100 text-slate-700 dark:bg-slate-700 dark:text-slate-200'}`}>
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
            {leads.length === 0 && (
              <tr>
                <td colSpan={6} className="px-4 py-8 text-center" style={{ color: 'var(--text-muted)' }}>
                  سرنخی نیست
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}
'''
(FE / "components" / "LeadsTable.jsx").write_text(NEW_LEADS_TABLE, encoding="utf-8")
print("  + LeadsTable.jsx: rewritten")

# ---- 3. QuickLinks.jsx ----
print()
print("[3] frontend QuickLinks.jsx (add /projects + /tickets):")

NEW_QUICKLINKS = r'''import { Link } from 'react-router-dom'

const LINKS = [
  { to: '/projects', label: 'پروژه‌ها', icon: '📁' },
  { to: '/tickets', label: 'تیکت‌ها', icon: '🎫' },
  { to: '/leads/new', label: 'سرنخ جدید', icon: '➕' },
  { to: '/team', label: 'اعضای تیم', icon: '👥' },
  { to: '/roles', label: 'نقش‌ها و دسترسی', icon: '🛡️' },
  { to: '/profile', label: 'پروفایل', icon: '👤' },
  { to: '/settings?tab=tenants', label: 'فضاهای کاری', icon: '🏢' },
  { to: '/settings?tab=audit', label: 'لاگ‌ها', icon: '📋' },
]

export default function QuickLinks() {
  return (
    <div className="rounded-2xl shadow-sm p-5" style={{ background: 'var(--surface)' }}>
      <h2 className="font-bold mb-4" style={{ color: 'var(--text)' }}>
        دسترسی سریع
      </h2>
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-3">
        {LINKS.map((l) => (
          <Link
            key={l.to}
            to={l.to}
            className="flex items-center gap-2 px-4 py-3 rounded-xl border hover:opacity-80 text-sm"
            style={{ borderColor: 'var(--border)', color: 'var(--text)' }}
          >
            <span>{l.icon}</span>
            <span>{l.label}</span>
          </Link>
        ))}
      </div>
    </div>
  )
}
'''
(FE / "components" / "QuickLinks.jsx").write_text(NEW_QUICKLINKS, encoding="utf-8")
print("  + QuickLinks.jsx: rewritten (+2 links)")

# ---- 4. TicketsWidget.jsx (new) ----
print()
print("[4] frontend TicketsWidget.jsx (new):")

TICKETS_WIDGET = r'''import { Link } from 'react-router-dom'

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

const CARD_STYLE = {
  background: 'var(--surface)',
  border: '1px solid var(--border)',
}

export default function TicketsWidget({ tickets, totalCount }) {
  return (
    <div className="rounded-2xl shadow-sm overflow-hidden" style={CARD_STYLE}>
      <div
        className="px-5 py-4 flex justify-between items-center"
        style={{ borderBottom: '1px solid var(--border)' }}
      >
        <div className="flex items-center gap-2">
          <h2 className="font-bold" style={{ color: 'var(--text)' }}>
            تیکت‌های اخیر
          </h2>
          <span
            className="text-xs px-2 py-0.5 rounded-full"
            style={{ background: 'var(--brand-soft)', color: 'var(--brand)' }}
          >
            {totalCount} کل
          </span>
        </div>
        <Link
          to="/tickets"
          className="text-xs hover:opacity-80"
          style={{ color: 'var(--text-muted)' }}
        >
          مشاهده همه ←
        </Link>
      </div>

      {(!tickets || tickets.length === 0) ? (
        <div className="p-8 text-center" style={{ color: 'var(--text-muted)' }}>
          تیکتی ثبت نشده
        </div>
      ) : (
        <div>
          {tickets.map((t) => (
            <Link
              key={t.id}
              to={t.project_code ? `/projects/${t.project_code}` : '/tickets'}
              className="block px-5 py-3 hover:bg-slate-50 dark:hover:bg-slate-800/40"
              style={{ borderBottom: '1px solid var(--border)' }}
            >
              <div className="flex justify-between items-start gap-3">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-1">
                    <span className={`text-xs px-2 py-0.5 rounded-full ${SOURCE_STYLE[t.source] || ''}`}>
                      {SOURCE_LABELS[t.source] || t.source}
                    </span>
                    <span className={`text-xs px-2 py-0.5 rounded-full ${STATUS_STYLE[t.status] || ''}`}>
                      {STATUS_LABELS[t.status] || t.status}
                    </span>
                  </div>
                  <div className="font-medium text-sm truncate" style={{ color: 'var(--text)' }}>
                    {t.subject}
                  </div>
                  <div className="text-xs mt-1 truncate" style={{ color: 'var(--text-muted)' }}>
                    {t.body}
                  </div>
                </div>
                <div className="text-xs whitespace-nowrap" style={{ color: 'var(--text-muted)' }}>
                  {new Date(t.created_at).toLocaleDateString('fa-IR')}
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
(FE / "components" / "TicketsWidget.jsx").write_text(TICKETS_WIDGET, encoding="utf-8")
print("  + TicketsWidget.jsx: created")

# ---- 5. TicketsPage.jsx (new) ----
print()
print("[5] frontend TicketsPage.jsx (new):")

TICKETS_PAGE = r'''import { useEffect, useState } from 'react'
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
                    <div className="font-medium truncate" style={{ color: 'var(--text)' }}>{t.subject}</div>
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
'''
(FE / "pages" / "TicketsPage.jsx").write_text(TICKETS_PAGE, encoding="utf-8")
print("  + TicketsPage.jsx: created")

# ---- 6. Dashboard.jsx patches ----
print()
print("[6] frontend Dashboard.jsx:")

DASH = FE / "pages" / "Dashboard.jsx"

# 6a import
patch_file(
    DASH,
    "import QuickLinks from '../components/QuickLinks'",
    "import QuickLinks from '../components/QuickLinks'\nimport TicketsWidget from '../components/TicketsWidget'",
    "Dashboard import TicketsWidget",
)

# 6b state
patch_file(
    DASH,
    "  const [online, setOnline] = useState(0)\n  const [loading, setLoading] = useState(true)",
    "  const [online, setOnline] = useState(0)\n  const [tickets, setTickets] = useState([])\n  const [loading, setLoading] = useState(true)",
    "Dashboard state tickets",
)

# 6c computed
patch_file(
    DASH,
    "  const totalClients = tenants.reduce((s, t) => s + (t.clients_count || 0), 0)",
    "  const totalClients = tenants.reduce((s, t) => s + (t.clients_count || 0), 0)\n  const openTickets = tickets.filter((t) => t.status === 'open').length",
    "Dashboard openTickets",
)

# 6d fetch block
patch_file(
    DASH,
    """    Promise.allSettled([
      api.get('/tenants/'),
      api.get('/crm/leads/', { params: { all: 'true' } }),
      api.get('/audit-logs/', { params: { page_size: 100 } }),
      api.get('/online-users/'),
    ]).then(([t, l, a, o]) => {
      if (t.status === 'fulfilled') setTenants(t.value.data.results ?? t.value.data)
      if (l.status === 'fulfilled') setLeads(l.value.data.results ?? l.value.data)
      if (a.status === 'fulfilled') setLogs(a.value.data.results ?? a.value.data)
      if (o.status === 'fulfilled') setOnline(o.value.data.count ?? 0)
      setLoading(false)
    })""",
    """    Promise.allSettled([
      api.get('/tenants/'),
      api.get('/crm/leads/', { params: { all: 'true' } }),
      api.get('/audit-logs/', { params: { page_size: 100 } }),
      api.get('/online-users/'),
      api.get('/tickets/'),
    ]).then(([t, l, a, o, tk]) => {
      if (t.status === 'fulfilled') setTenants(t.value.data.results ?? t.value.data)
      if (l.status === 'fulfilled') setLeads(l.value.data.results ?? l.value.data)
      if (a.status === 'fulfilled') setLogs(a.value.data.results ?? a.value.data)
      if (o.status === 'fulfilled') setOnline(o.value.data.count ?? 0)
      if (tk.status === 'fulfilled') setTickets(tk.value.data.results ?? tk.value.data)
      setLoading(false)
    })""",
    "Dashboard fetch tickets",
)

# 6e grid
patch_file(
    DASH,
    '<div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">',
    '<div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 xl:grid-cols-7 gap-4">',
    "Dashboard KPI grid 7 cols",
)

# 6f KPI card
patch_file(
    DASH,
    """        <OnlineKpi count={online} />
      </div>""",
    """        <OnlineKpi count={online} />
        <KpiCard label="تیکت‌های باز" value={openTickets} icon="🎫" accent="#dc2626" />
      </div>""",
    "Dashboard KPI ticket card",
)

# 6g widget row
patch_file(
    DASH,
    "      {/* Two-column main */}",
    """      {/* Tickets */}
      <TicketsWidget tickets={tickets.slice(0, 5)} totalCount={tickets.length} />

      {/* Two-column main */}""",
    "Dashboard +TicketsWidget row",
)

# ---- 7. App.jsx ----
print()
print("[7] frontend App.jsx (route /tickets):")

APP = FE / "App.jsx"

patch_file(
    APP,
    "import ProjectDetail from './pages/ProjectDetail'",
    "import ProjectDetail from './pages/ProjectDetail'\nimport TicketsPage from './pages/TicketsPage'",
    "App import TicketsPage",
)

patch_file(
    APP,
    '<Route path="*" element={<Navigate to="/" replace />} />',
    '<Route path="/tickets" element={<Protected><TicketsPage /></Protected>} />\n          <Route path="*" element={<Navigate to="/" replace />} />',
    "App route /tickets",
)

print()
print("=" * 60)
print("DONE")
print("=" * 60)
print()
print("Next:")
print("  1) backend: no migration needed (serializer change only)")
print("  2) frontend: Vite HMR auto-reloads")
print("  3) Browser: hard refresh (Ctrl+Shift+R) on /")
print()
print("Expected changes:")
print("  - Dashboard now has 7 KPI cards (including تیکت‌های باز)")
print("  - New 'تیکت‌های اخیر' widget after Charts row")
print("  - QuickLinks: added پروژه‌ها + تیکت‌ها")
print("  - LeadsTable now dark-mode compatible")
print("  - /tickets page works (list all tickets + filters)")