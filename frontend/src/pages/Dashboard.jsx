import { useEffect, useState, useMemo } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import api from '../api/client'
import { useTheme } from '../hooks/useTheme'
import { useBranding } from '../hooks/useBranding'
import { StatusBarChart, Last7DaysChart, ConversionRate } from '../components/Charts'

const STATUS_LABELS = {
  new: 'جدید',
  contacted: 'تماس گرفته',
  qualified: 'واجد شرایط',
  lost: 'از دست رفته',
}

const STATUS_COLORS = {
  new: 'bg-blue-100 text-blue-700 dark:bg-blue-900/40 dark:text-blue-300',
  contacted: 'bg-yellow-100 text-yellow-700 dark:bg-yellow-900/40 dark:text-yellow-300',
  qualified: 'bg-green-100 text-green-700 dark:bg-green-900/40 dark:text-green-300',
  lost: 'bg-red-100 text-red-700 dark:bg-red-900/40 dark:text-red-300',
}

const EMPTY_FORM = {
  title: '',
  contact_name: '',
  phone: '',
  source: '',
  status: 'new',
  notes: '',
}

export default function Dashboard() {
  const [user, setUser] = useState(null)
  const [leads, setLeads] = useState([])
  const [allLeads, setAllLeads] = useState([])
  const [tasks, setTasks] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [taskTab, setTaskTab] = useState('all')

  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState('all')
  const [page, setPage] = useState(1)
  const [totalCount, setTotalCount] = useState(0)
  const [ordering, setOrdering] = useState('-created_at')
  const [pageSize] = useState(20)

  const [showModal, setShowModal] = useState(false)
  const [editingId, setEditingId] = useState(null)
  const [form, setForm] = useState(EMPTY_FORM)
  const [saving, setSaving] = useState(false)
  const [formError, setFormError] = useState('')

  const navigate = useNavigate()
  const { theme, toggleTheme } = useTheme()
  const branding = useBranding()

  async function loadLeads() {
    const params = new URLSearchParams()
    params.set('page', String(page))
    if (statusFilter !== 'all') params.set('status', statusFilter)
    if (search.trim()) params.set('search', search.trim())
    params.set('ordering', ordering)

    const leadsRes = await api.get(`/crm/leads/?${params.toString()}`)

    if (Array.isArray(leadsRes.data)) {
      setLeads(leadsRes.data)
      setTotalCount(leadsRes.data.length)
    } else {
      setLeads(leadsRes.data.results || [])
      setTotalCount(leadsRes.data.count || 0)
    }
  }

  async function loadAllLeads() {
    try {
      const res = await api.get('/crm/leads/?all=true')
      const data = Array.isArray(res.data) ? res.data : res.data.results || []
      setAllLeads(data)
    } catch (err) {
      // ignore
    }
  }

  async function loadTasks() {
    const res = await api.get('/crm/activities/?is_done=false')
    const data = Array.isArray(res.data) ? res.data : res.data.results || []
    setTasks(data)
  }

  function logout() {
    localStorage.removeItem('access')
    localStorage.removeItem('refresh')
    navigate('/login')
  }

  useEffect(() => {
    async function load() {
      try {
        const [meRes] = await Promise.all([
          api.get('/me/'),
          loadTasks(),
          loadAllLeads(),
        ])
        setUser(meRes.data)
      } catch (err) {
        setError('خطا در دریافت اطلاعات')
      } finally {
        setLoading(false)
      }
    }
    load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  useEffect(() => {
    loadLeads()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [page, statusFilter, search, ordering])

  function openCreateModal() {
    setEditingId(null)
    setForm(EMPTY_FORM)
    setFormError('')
    setShowModal(true)
  }

  function openEditModal(lead) {
    setEditingId(lead.id)
    setForm({
      title: lead.title || '',
      contact_name: lead.contact_name || '',
      phone: lead.phone || '',
      source: lead.source || '',
      status: lead.status || 'new',
      notes: lead.notes || '',
    })
    setFormError('')
    setShowModal(true)
  }

  function closeModal() {
    if (saving) return
    setShowModal(false)
  }

  async function handleSubmit(e) {
    e.preventDefault()
    setFormError('')
    setSaving(true)
    try {
      if (editingId) {
        await api.patch(`/crm/leads/${editingId}/`, form)
      } else {
        await api.post('/crm/leads/', form)
      }
      await loadLeads()
      await loadAllLeads()
      setShowModal(false)
      setForm(EMPTY_FORM)
      setEditingId(null)
    } catch (err) {
      if (err.response?.data) {
        const firstKey = Object.keys(err.response.data)[0]
        const msg = err.response.data[firstKey]
        setFormError(Array.isArray(msg) ? msg[0] : String(msg))
      } else {
        setFormError('خطا در ذخیره سرنخ')
      }
    } finally {
      setSaving(false)
    }
  }

  async function handleDelete(id) {
    if (!window.confirm('این سرنخ حذف شود؟')) return
    try {
      await api.delete(`/crm/leads/${id}/`)
      await loadLeads()
      await loadAllLeads()
    } catch (err) {
      alert('خطا در حذف سرنخ')
    }
  }

  function handleSort(field) {
    if (ordering === field) {
      setOrdering(`-${field}`)
    } else if (ordering === `-${field}`) {
      setOrdering(field)
    } else {
      setOrdering(`-${field}`)
    }
    setPage(1)
  }

  async function completeTask(taskId) {
    try {
      await api.patch(`/crm/activities/${taskId}/`, { is_done: true })
      await loadTasks()
    } catch (err) {
      alert('خطا در بستن پیگیری')
    }
  }

  async function exportCSV() {
    try {
      const params = new URLSearchParams()
      params.set('all', 'true')
      if (statusFilter !== 'all') params.set('status', statusFilter)
      if (search.trim()) params.set('search', search.trim())
      params.set('ordering', ordering)

      const res = await api.get(`/crm/leads/?${params.toString()}`)
      const data = Array.isArray(res.data) ? res.data : res.data.results || []

      if (data.length === 0) {
        alert('سرنخی برای خروجی وجود ندارد')
        return
      }

      const statusLabels = {
        new: 'جدید',
        contacted: 'تماس گرفته',
        qualified: 'واجد شرایط',
        lost: 'از دست رفته',
      }

      const headers = [
        'عنوان',
        'نام تماس',
        'موبایل',
        'منبع',
        'وضعیت',
        'یادداشت',
        'تاریخ ثبت',
      ]

      const escapeCSV = (val) => {
        if (val === null || val === undefined) return ''
        const str = String(val)
        if (str.includes(',') || str.includes('"') || str.includes('\n')) {
          return `"${str.replace(/"/g, '""')}"`
        }
        return str
      }

      const rows = data.map((lead) => [
        lead.title || '',
        lead.contact_name || '',
        lead.phone || '',
        lead.source || '',
        statusLabels[lead.status] || lead.status || '',
        lead.notes || '',
        new Date(lead.created_at).toLocaleString('fa-IR'),
      ])

      const csvContent =
        '\uFEFF' +
        [
          headers.map(escapeCSV).join(','),
          ...rows.map((row) => row.map(escapeCSV).join(',')),
        ].join('\n')

      const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' })
      const url = URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = `solset-leads-${new Date().toISOString().slice(0, 10)}.csv`
      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)
      URL.revokeObjectURL(url)
    } catch (err) {
      alert('خطا در خروجی گرفتن')
    }
  }

  const stats = useMemo(() => {
    const base = { all: allLeads.length, new: 0, contacted: 0, qualified: 0, lost: 0 }
    for (const l of allLeads) {
      if (base[l.status] !== undefined) base[l.status] += 1
    }
    return base
  }, [allLeads])

  const { overdueTasks, todayTasks, thisWeekTasks, sortedTasks } = useMemo(() => {
    const now = new Date()
    const todayStart = new Date(now.getFullYear(), now.getMonth(), now.getDate())
    const todayEnd = new Date(todayStart.getTime() + 24 * 60 * 60 * 1000)
    const weekEnd = new Date(todayStart.getTime() + 7 * 24 * 60 * 60 * 1000)

    const overdue = []
    const today = []
    const thisWeek = []

    const sorted = [...tasks].sort((a, b) => {
      if (a.due_date && b.due_date) {
        return new Date(a.due_date) - new Date(b.due_date)
      }
      if (a.due_date) return -1
      if (b.due_date) return 1
      return new Date(b.created_at) - new Date(a.created_at)
    })

    for (const t of sorted) {
      if (!t.due_date) continue
      const due = new Date(t.due_date)
      if (due < now) overdue.push(t)
      else if (due < todayEnd) today.push(t)
      else if (due < weekEnd) thisWeek.push(t)
    }

    return {
      overdueTasks: overdue,
      todayTasks: today,
      thisWeekTasks: thisWeek,
      sortedTasks: sorted,
    }
  }, [tasks])

  const visibleTasks = useMemo(() => {
    if (taskTab === 'overdue') return overdueTasks
    if (taskTab === 'today') return todayTasks
    if (taskTab === 'week') return thisWeekTasks
    return sortedTasks
  }, [taskTab, sortedTasks, overdueTasks, todayTasks, thisWeekTasks])

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-900 flex items-center justify-center text-white">
        در حال بارگذاری...
      </div>
    )
  }

  return (
    <div
      className="min-h-screen bg-slate-100 dark:bg-slate-900 transition-colors"
      dir="rtl"
    >
      {/* ⬇️ هدر بوردویی با لوگو */}
      <header
        className="shadow-sm"
        style={{ backgroundColor: branding.primary_color || '#7F1734' }}
      >
        <div className="max-w-6xl mx-auto px-4 py-3 flex items-center justify-between gap-3">
          <Link to="/dashboard" className="flex items-center gap-3 min-w-0">
            {branding.logo_url ? (
              <img
                src={branding.logo_url}
                alt={branding.name}
                className="h-12 object-contain"
              />
            ) : (
              <div className="text-white">
                <div className="text-lg font-bold">{branding.name}</div>
                {branding.tagline && (
                  <div className="text-xs text-white/70">
                    {branding.tagline}
                  </div>
                )}
              </div>
            )}
          </Link>

          <div className="flex items-center gap-2 md:gap-3">
            {user && (
              <Link
                to="/profile"
                className="text-sm text-white text-left hover:text-white/80 hidden sm:block"
              >
                <div dir="ltr">{user.full_name || user.email}</div>
                {user.tenant_name && (
                  <div className="text-xs text-white/60">
                    {user.tenant_name}
                  </div>
                )}
              </Link>
            )}
            <button
              onClick={toggleTheme}
              className="text-sm bg-white/10 hover:bg-white/20 text-white px-3 py-1.5 rounded-lg transition-colors"
              title={theme === 'dark' ? 'حالت روشن' : 'حالت تیره'}
            >
              {theme === 'dark' ? '☀️' : '🌙'}
            </button>
            <Link
              to="/team"
              className="text-sm bg-white/10 hover:bg-white/20 text-white px-3 py-1.5 rounded-lg transition-colors"
            >
              تیم
            </Link>
            <button
              onClick={logout}
              className="text-sm bg-white/10 hover:bg-white/20 text-white px-3 py-1.5 rounded-lg transition-colors"
            >
              خروج
            </button>
          </div>
        </div>
      </header>

      <main className="max-w-6xl mx-auto px-4 py-6 space-y-6">
        {error && (
          <div className="bg-red-50 dark:bg-red-900/30 border border-red-200 dark:border-red-800 text-red-700 dark:text-red-400 rounded-lg p-4">
            {error}
          </div>
        )}

        {/* KPI Cards */}
        <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
          <div className="bg-white dark:bg-slate-800 rounded-xl shadow-sm p-4">
            <div className="text-xs text-slate-500 dark:text-slate-400 mb-1">
              کل سرنخ‌ها
            </div>
            <div className="text-2xl font-bold text-slate-900 dark:text-slate-100">
              {stats.all}
            </div>
          </div>
          <div className="bg-white dark:bg-slate-800 rounded-xl shadow-sm p-4">
            <div className="text-xs text-slate-500 dark:text-slate-400 mb-1">
              جدید
            </div>
            <div className="text-2xl font-bold text-blue-600 dark:text-blue-400">
              {stats.new}
            </div>
          </div>
          <div className="bg-white dark:bg-slate-800 rounded-xl shadow-sm p-4">
            <div className="text-xs text-slate-500 dark:text-slate-400 mb-1">
              تماس گرفته
            </div>
            <div className="text-2xl font-bold text-yellow-600 dark:text-yellow-400">
              {stats.contacted}
            </div>
          </div>
          <div className="bg-white dark:bg-slate-800 rounded-xl shadow-sm p-4">
            <div className="text-xs text-slate-500 dark:text-slate-400 mb-1">
              واجد شرایط
            </div>
            <div className="text-2xl font-bold text-green-600 dark:text-green-400">
              {stats.qualified}
            </div>
          </div>
          <div className="bg-white dark:bg-slate-800 rounded-xl shadow-sm p-4">
            <div className="text-xs text-slate-500 dark:text-slate-400 mb-1">
              از دست رفته
            </div>
            <div className="text-2xl font-bold text-red-600 dark:text-red-400">
              {stats.lost}
            </div>
          </div>
        </div>

        {/* Charts */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <StatusBarChart leads={allLeads} />
          <Last7DaysChart leads={allLeads} />
          <ConversionRate leads={allLeads} />
        </div>

        {/* Overdue alert banner */}
        {overdueTasks.length > 0 && (
          <div className="bg-red-50 dark:bg-red-900/30 border-2 border-red-300 dark:border-red-700 rounded-xl p-4 flex items-center justify-between">
            <div className="flex items-center gap-3">
              <span className="text-2xl">⚠️</span>
              <div>
                <div className="font-semibold text-red-700 dark:text-red-300">
                  {overdueTasks.length} پیگیری عقب‌افتاده داری!
                </div>
                <div className="text-xs text-red-600 dark:text-red-400">
                  سررسید این پیگیری‌ها گذشته است.
                </div>
              </div>
            </div>
            <button
              onClick={() => setTaskTab('overdue')}
              className="bg-red-600 hover:bg-red-700 text-white text-sm font-medium px-3 py-1.5 rounded-lg shrink-0"
            >
              مشاهده
            </button>
          </div>
        )}

        {/* Open Follow-ups widget */}
        {sortedTasks.length > 0 && (
          <div className="bg-white dark:bg-slate-800 rounded-xl shadow-sm p-6">
            <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-3 mb-4">
              <h2 className="text-lg font-semibold text-slate-900 dark:text-slate-100 flex items-center gap-2 flex-wrap">
                🔔 پیگیری‌های باز ({sortedTasks.length})
                {overdueTasks.length > 0 && (
                  <span className="text-xs bg-red-100 dark:bg-red-900/40 text-red-700 dark:text-red-300 px-2 py-0.5 rounded-full">
                    {overdueTasks.length} عقب‌افتاده
                  </span>
                )}
              </h2>

              <div className="flex flex-wrap gap-1 text-xs">
                <button
                  onClick={() => setTaskTab('all')}
                  className={`px-3 py-1.5 rounded-lg ${
                    taskTab === 'all'
                      ? 'bg-blue-600 text-white'
                      : 'bg-slate-100 dark:bg-slate-700 text-slate-700 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-600'
                  }`}
                >
                  همه ({sortedTasks.length})
                </button>
                <button
                  onClick={() => setTaskTab('overdue')}
                  className={`px-3 py-1.5 rounded-lg ${
                    taskTab === 'overdue'
                      ? 'bg-red-600 text-white'
                      : 'bg-slate-100 dark:bg-slate-700 text-slate-700 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-600'
                  }`}
                >
                  عقب‌افتاده ({overdueTasks.length})
                </button>
                <button
                  onClick={() => setTaskTab('today')}
                  className={`px-3 py-1.5 rounded-lg ${
                    taskTab === 'today'
                      ? 'bg-orange-600 text-white'
                      : 'bg-slate-100 dark:bg-slate-700 text-slate-700 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-600'
                  }`}
                >
                  امروز ({todayTasks.length})
                </button>
                <button
                  onClick={() => setTaskTab('week')}
                  className={`px-3 py-1.5 rounded-lg ${
                    taskTab === 'week'
                      ? 'bg-yellow-600 text-white'
                      : 'bg-slate-100 dark:bg-slate-700 text-slate-700 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-600'
                  }`}
                >
                  این هفته ({thisWeekTasks.length})
                </button>
              </div>
            </div>

            {visibleTasks.length === 0 ? (
              <p className="text-slate-500 dark:text-slate-400 text-center py-6 text-sm">
                {taskTab === 'overdue'
                  ? 'هیچ پیگیری عقب‌افتاده‌ای نداری ✅'
                  : taskTab === 'today'
                  ? 'پیگیری برای امروز نداری'
                  : taskTab === 'week'
                  ? 'پیگیری برای این هفته نداری'
                  : 'پیگیری بازی نداری'}
              </p>
            ) : (
              <div className="space-y-2">
                {visibleTasks.slice(0, 10).map((task) => {
                  const isOverdue =
                    task.due_date && new Date(task.due_date) < new Date()
                  return (
                    <div
                      key={task.id}
                      className={`flex items-center justify-between gap-3 p-3 border rounded-lg ${
                        isOverdue
                          ? 'border-red-300 dark:border-red-700 bg-red-50/50 dark:bg-red-900/20'
                          : 'border-slate-200 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-700/50'
                      }`}
                    >
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2 flex-wrap">
                          <Link
                            to={`/leads/${task.lead}`}
                            className="font-medium text-blue-600 dark:text-blue-400 hover:underline text-sm"
                          >
                            {task.lead_title}
                          </Link>
                          {isOverdue && (
                            <span className="text-xs bg-red-100 dark:bg-red-900/40 text-red-700 dark:text-red-300 px-2 py-0.5 rounded-full">
                              عقب‌افتاده
                            </span>
                          )}
                        </div>
                        <div className="text-xs text-slate-600 dark:text-slate-400 mt-1 truncate">
                          {task.description}
                        </div>
                        {task.due_date && (
                          <div
                            className={`text-xs mt-1 ${
                              isOverdue
                                ? 'text-red-600 dark:text-red-400 font-medium'
                                : 'text-slate-500 dark:text-slate-400'
                            }`}
                          >
                            سررسید:{' '}
                            {new Date(task.due_date).toLocaleString('fa-IR')}
                          </div>
                        )}
                      </div>
                      <button
                        onClick={() => completeTask(task.id)}
                        className="text-xs bg-green-600 hover:bg-green-700 text-white px-3 py-1.5 rounded-lg shrink-0"
                      >
                        انجام شد
                      </button>
                    </div>
                  )
                })}
                {visibleTasks.length > 10 && (
                  <div className="text-xs text-slate-500 dark:text-slate-400 text-center pt-2">
                    و {visibleTasks.length - 10} پیگیری دیگر...
                  </div>
                )}
              </div>
            )}
          </div>
        )}

        {/* Leads table card */}
        <div className="bg-white dark:bg-slate-800 rounded-xl shadow-sm p-6">
          <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-3 mb-4">
            <h2 className="text-lg font-semibold text-slate-900 dark:text-slate-100">
              سرنخ‌ها ({leads.length} از {totalCount})
            </h2>

            <div className="flex flex-wrap items-center gap-2">
              <input
                type="text"
                value={search}
                onChange={(e) => {
                  setSearch(e.target.value)
                  setPage(1)
                }}
                placeholder="جستجو در عنوان، نام، موبایل..."
                className="px-3 py-2 border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-slate-100 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-[var(--brand)] w-56"
              />
              <select
                value={statusFilter}
                onChange={(e) => {
                  setStatusFilter(e.target.value)
                  setPage(1)
                }}
                className="px-3 py-2 border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-slate-100 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-[var(--brand)]"
              >
                <option value="all">همه وضعیت‌ها</option>
                <option value="new">جدید</option>
                <option value="contacted">تماس گرفته</option>
                <option value="qualified">واجد شرایط</option>
                <option value="lost">از دست رفته</option>
              </select>
              <button
                onClick={exportCSV}
                className="bg-green-600 hover:bg-green-700 text-white text-sm font-medium px-4 py-2 rounded-lg transition-colors"
              >
                خروجی CSV
              </button>
              <button
                onClick={openCreateModal}
                className="text-white text-sm font-medium px-4 py-2 rounded-lg transition-all hover:brightness-90"
                style={{ backgroundColor: 'var(--brand)' }}
              >
                + افزودن سرنخ
              </button>
            </div>
          </div>

          {leads.length === 0 ? (
            <p className="text-slate-500 dark:text-slate-400 text-center py-8">
              {allLeads.length === 0
                ? 'هنوز سرنخی ثبت نشده است.'
                : 'سرنخی با این فیلتر/جستجو پیدا نشد.'}
            </p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-slate-200 dark:border-slate-700 text-slate-500 dark:text-slate-400">
                    <th
                      className="text-right py-2 px-2 cursor-pointer hover:text-slate-700 dark:hover:text-slate-200"
                      onClick={() => handleSort('title')}
                    >
                      عنوان{' '}
                      {ordering === 'title'
                        ? '▲'
                        : ordering === '-title'
                        ? '▼'
                        : ''}
                    </th>
                    <th
                      className="text-right py-2 px-2 cursor-pointer hover:text-slate-700 dark:hover:text-slate-200"
                      onClick={() => handleSort('contact_name')}
                    >
                      نام تماس{' '}
                      {ordering === 'contact_name'
                        ? '▲'
                        : ordering === '-contact_name'
                        ? '▼'
                        : ''}
                    </th>
                    <th className="text-right py-2 px-2">موبایل</th>
                    <th className="text-right py-2 px-2">منبع</th>
                    <th
                      className="text-right py-2 px-2 cursor-pointer hover:text-slate-700 dark:hover:text-slate-200"
                      onClick={() => handleSort('status')}
                    >
                      وضعیت{' '}
                      {ordering === 'status'
                        ? '▲'
                        : ordering === '-status'
                        ? '▼'
                        : ''}
                    </th>
                    <th className="text-right py-2 px-2">عملیات</th>
                  </tr>
                </thead>
                <tbody>
                  {leads.map((lead) => (
                    <tr
                      key={lead.id}
                      className="border-b border-slate-100 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-700/50"
                    >
                      <td className="py-2 px-2 font-medium">
                        <Link
                          to={`/leads/${lead.id}`}
                          className="text-blue-600 dark:text-blue-400 hover:underline"
                        >
                          {lead.title}
                        </Link>
                      </td>
                      <td className="py-2 px-2 text-slate-900 dark:text-slate-100">
                        {lead.contact_name}
                      </td>
                      <td
                        className="py-2 px-2 text-slate-900 dark:text-slate-100"
                        dir="ltr"
                      >
                        {lead.phone}
                      </td>
                      <td className="py-2 px-2 text-slate-900 dark:text-slate-100">
                        {lead.source || '—'}
                      </td>
                      <td className="py-2 px-2">
                        <span
                          className={`inline-block px-2 py-0.5 rounded-full text-xs ${
                            STATUS_COLORS[lead.status] ||
                            'bg-slate-100 text-slate-700 dark:bg-slate-700 dark:text-slate-300'
                          }`}
                        >
                          {STATUS_LABELS[lead.status] || lead.status}
                        </span>
                      </td>
                      <td className="py-2 px-2 whitespace-nowrap">
                        <button
                          onClick={() => openEditModal(lead)}
                          className="text-blue-600 dark:text-blue-400 hover:text-blue-800 dark:hover:text-blue-300 text-xs ml-3"
                        >
                          ویرایش
                        </button>
                        <button
                          onClick={() => handleDelete(lead.id)}
                          className="text-red-600 dark:text-red-400 hover:text-red-800 dark:hover:text-red-300 text-xs"
                        >
                          حذف
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {totalCount > pageSize && (
            <div className="flex items-center justify-between mt-4 text-sm">
              <div className="text-slate-500 dark:text-slate-400">
                صفحه {page} از {Math.ceil(totalCount / pageSize)}
              </div>
              <div className="flex gap-2">
                <button
                  onClick={() => setPage((p) => Math.max(1, p - 1))}
                  disabled={page === 1}
                  className="px-3 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-700 hover:bg-slate-200 dark:hover:bg-slate-600 disabled:opacity-50 disabled:cursor-not-allowed text-slate-900 dark:text-slate-100"
                >
                  قبلی
                </button>
                <button
                  onClick={() => setPage((p) => p + 1)}
                  disabled={page * pageSize >= totalCount}
                  className="px-3 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-700 hover:bg-slate-200 dark:hover:bg-slate-600 disabled:opacity-50 disabled:cursor-not-allowed text-slate-900 dark:text-slate-100"
                >
                  بعدی
                </button>
              </div>
            </div>
          )}
        </div>
      </main>

      {showModal && (
        <div
          className="fixed inset-0 bg-black/50 flex items-center justify-center p-4 z-50"
          onClick={closeModal}
        >
          <div
            className="bg-white dark:bg-slate-800 rounded-2xl shadow-2xl w-full max-w-lg p-6"
            onClick={(e) => e.stopPropagation()}
          >
            <h3 className="text-lg font-bold text-slate-900 dark:text-slate-100 mb-4">
              {editingId ? 'ویرایش سرنخ' : 'افزودن سرنخ جدید'}
            </h3>

            <form onSubmit={handleSubmit} className="space-y-3">
              <div>
                <label className="block text-sm text-slate-700 dark:text-slate-300 mb-1">
                  عنوان *
                </label>
                <input
                  type="text"
                  value={form.title}
                  onChange={(e) => setForm({ ...form, title: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-slate-100 rounded-lg focus:outline-none focus:ring-2 focus:ring-[var(--brand)]"
                  required
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-sm text-slate-700 dark:text-slate-300 mb-1">
                    نام تماس *
                  </label>
                  <input
                    type="text"
                    value={form.contact_name}
                    onChange={(e) =>
                      setForm({ ...form, contact_name: e.target.value })
                    }
                    className="w-full px-3 py-2 border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-slate-100 rounded-lg focus:outline-none focus:ring-2 focus:ring-[var(--brand)]"
                    required
                  />
                </div>
                <div>
                  <label className="block text-sm text-slate-700 dark:text-slate-300 mb-1">
                    موبایل *
                  </label>
                  <input
                    type="text"
                    value={form.phone}
                    onChange={(e) => setForm({ ...form, phone: e.target.value })}
                    dir="ltr"
                    className="w-full px-3 py-2 border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-slate-100 rounded-lg focus:outline-none focus:ring-2 focus:ring-[var(--brand)] text-left"
                    required
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-sm text-slate-700 dark:text-slate-300 mb-1">
                    منبع
                  </label>
                  <input
                    type="text"
                    value={form.source}
                    onChange={(e) =>
                      setForm({ ...form, source: e.target.value })
                    }
                    className="w-full px-3 py-2 border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-slate-100 rounded-lg focus:outline-none focus:ring-2 focus:ring-[var(--brand)]"
                    placeholder="مثلاً اینستاگرام"
                  />
                </div>
                <div>
                  <label className="block text-sm text-slate-700 dark:text-slate-300 mb-1">
                    وضعیت
                  </label>
                  <select
                    value={form.status}
                    onChange={(e) =>
                      setForm({ ...form, status: e.target.value })
                    }
                    className="w-full px-3 py-2 border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-slate-100 rounded-lg focus:outline-none focus:ring-2 focus:ring-[var(--brand)]"
                  >
                    <option value="new">جدید</option>
                    <option value="contacted">تماس گرفته</option>
                    <option value="qualified">واجد شرایط</option>
                    <option value="lost">از دست رفته</option>
                  </select>
                </div>
              </div>

              <div>
                <label className="block text-sm text-slate-700 dark:text-slate-300 mb-1">
                  یادداشت
                </label>
                <textarea
                  value={form.notes}
                  onChange={(e) => setForm({ ...form, notes: e.target.value })}
                  rows={3}
                  className="w-full px-3 py-2 border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-slate-100 rounded-lg focus:outline-none focus:ring-2 focus:ring-[var(--brand)]"
                />
              </div>

              {formError && (
                <div className="bg-red-50 dark:bg-red-900/30 border border-red-200 dark:border-red-800 text-red-700 dark:text-red-400 text-sm rounded-lg p-3">
                  {formError}
                </div>
              )}

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={closeModal}
                  disabled={saving}
                  className="px-4 py-2 rounded-lg bg-slate-100 dark:bg-slate-700 hover:bg-slate-200 dark:hover:bg-slate-600 text-slate-700 dark:text-slate-300 text-sm"
                >
                  انصراف
                </button>
                <button
                  type="submit"
                  disabled={saving}
                  className="px-4 py-2 rounded-lg text-white text-sm font-medium transition-all hover:brightness-90 disabled:opacity-50"
                  style={{ backgroundColor: 'var(--brand)' }}
                >
                  {saving
                    ? 'در حال ذخیره...'
                    : editingId
                    ? 'ذخیره تغییرات'
                    : 'ذخیره'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}