import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { useTheme } from '../context/ThemeContext'
import api from '../api/client'
import KpiCard from '../components/KpiCard'
import OnlineKpi from '../components/OnlineKpi'
import LeadsTable from '../components/LeadsTable'
import AuditLogList from '../components/AuditLogList'
import LogsBarChart from '../components/LogsBarChart'
import StatusDonut from '../components/StatusDonut'
import QuickLinks from '../components/QuickLinks'
import TicketsWidget from '../components/TicketsWidget'
import MeetingRequestsWidget from '../components/MeetingRequestsWidget'

export default function Dashboard() {
  const { user, logout } = useAuth()
  const { dark, toggle } = useTheme()
  const [tenants, setTenants] = useState([])
  const [leads, setLeads] = useState([])
  const [logs, setLogs] = useState([])
  const [online, setOnline] = useState(0)
  const [tickets, setTickets] = useState([])
  const [meetings, setMeetings] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    Promise.allSettled([
      api.get('/tenants/'),
      api.get('/crm/leads/', { params: { all: 'true' } }),
      api.get('/audit-logs/', { params: { page_size: 100 } }),
      api.get('/online-users/'),
      api.get('/tickets/'),
      api.get('/meeting-requests/'),
    ]).then(([t, l, a, o, tk, mr]) => {
      if (t.status === 'fulfilled') setTenants(t.value.data.results ?? t.value.data)
      if (l.status === 'fulfilled') setLeads(l.value.data.results ?? l.value.data)
      if (a.status === 'fulfilled') setLogs(a.value.data.results ?? a.value.data)
      if (o.status === 'fulfilled') setOnline(o.value.data.count ?? 0)
      if (tk.status === 'fulfilled') setTickets(tk.value.data.results ?? tk.value.data)
      if (mr.status === 'fulfilled') setMeetings(mr.value.data.results ?? mr.value.data)
      setLoading(false)
    })
  }, [])

  const totalUsers = tenants.reduce((s, t) => s + (t.users_count || 0), 0)
  const totalLeads = leads.length
  const totalClients = tenants.reduce((s, t) => s + (t.clients_count || 0), 0)
  const openTickets = tickets.filter((t) => t.status === 'open').length
  const pendingMeetings = meetings.filter((m) => m.status === 'pending').length

  if (loading) {
    return (
      <div dir="rtl" className="min-h-screen flex items-center justify-center"
           style={{ color: 'var(--text-muted)' }}>
        در حال بارگذاری...
      </div>
    )
  }

  return (
    <div dir="rtl" className="min-h-screen p-6 space-y-6" style={{ background: 'var(--surface-alt)' }}>
      {/* Header */}
      <header className="flex justify-between items-center">
        <div className="flex items-center gap-3">
          <h1 className="text-2xl font-bold" style={{ color: 'var(--text)' }}>پنل مدیریت Solset AI</h1>
          <span className="px-2 py-0.5 rounded-full text-xs font-bold"
                style={{ background: 'var(--brand-soft)', color: 'var(--brand)' }}>
            Superadmin
          </span>
        </div>

        <div className="flex items-center gap-2">
         <Link to="/profile"
          className="px-4 py-2 rounded-lg border text-sm"
          style={{ borderColor: 'var(--border)', color: 'var(--text)' }}>
          👤 {user?.full_name || 'پروفایل'}
          </Link>
          {user?.is_superuser && (
            <Link to="/settings"
              className="px-4 py-2 rounded-lg border text-sm"
              style={{ borderColor: 'var(--border)', color: 'var(--text)' }}>
              ⚙️ تنظیمات
            </Link>
          )}
          <button onClick={toggle}
            className="w-10 h-10 rounded-lg border flex items-center justify-center"
            style={{ borderColor: 'var(--border)', color: 'var(--text)' }}>
            {dark ? '☀️' : '🌙'}
          </button>
          <button onClick={logout}
            className="px-4 py-2 rounded-lg border text-sm"
            style={{ borderColor: 'var(--border)', color: '#dc2626' }}>
            خروج
          </button>
        </div>
      </header>

      {/* KPI Cards */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 xl:grid-cols-7 gap-4">
        <KpiCard label="فضاهای کاری" value={tenants.length} icon="🏢" to="/settings?tab=tenants" />
        <KpiCard label="کاربران" value={totalUsers} icon="👤" accent="#2563eb" to="/team" />
        <KpiCard label="سرنخ‌ها" value={totalLeads} icon="🎯" accent="#16a34a" to="/leads" />
        <KpiCard label="کارفرماها" value={totalClients} icon="🤝" accent="#d97706" to="/clients" />
        <KpiCard label="لاگ‌های ممیزی" value={logs.length} icon="📋" accent="#7c3aed" to="/audit-logs" />
        <OnlineKpi count={online} />
        <KpiCard label="تیکت‌های باز" value={openTickets} icon="🎫" accent="#dc2626" to="/tickets" />
      </div>

      {/* Charts row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2">
          <LogsBarChart logs={logs} />
        </div>
        <StatusDonut leads={leads} />
      </div>

      {/* Meetings + Tickets */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <TicketsWidget tickets={tickets.slice(0, 5)} totalCount={tickets.length} />
        <MeetingRequestsWidget meetings={meetings.slice(0, 5)} pendingCount={pendingMeetings} />
      </div>

      {/* Two-column main */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2">
          <LeadsTable leads={leads.slice(0, 8)} />
        </div>
        <AuditLogList logs={logs.slice(0, 12)} />
      </div>

      <QuickLinks />
    </div>
  )
}