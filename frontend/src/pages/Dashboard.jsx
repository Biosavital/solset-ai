import { useEffect, useState, useMemo } from 'react'
import { useNavigate } from 'react-router-dom'
import api from '../api/client'
import { useTheme } from '../hooks/useTheme'
import { useBranding } from '../hooks/useBranding'
import { useLeads } from '../hooks/useLeads'
import { useTasks } from '../hooks/useTasks'
import { exportLeadsToCSV } from '../utils/csvExport'
import { StatusBarChart, Last7DaysChart, ConversionRate } from '../components/Charts'
import DashboardHeader from '../components/dashboard/DashboardHeader'
import KpiCards from '../components/dashboard/KpiCards'
import OverdueBanner from '../components/dashboard/OverdueBanner'
import TasksWidget from '../components/dashboard/TasksWidget'
import LeadsToolbar from '../components/dashboard/LeadsToolbar'
import LeadsTable from '../components/dashboard/LeadsTable'
import LeadFormModal from '../components/dashboard/LeadFormModal'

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
  const [userLoading, setUserLoading] = useState(true)
  const [initialError, setInitialError] = useState('')

  const [showModal, setShowModal] = useState(false)
  const [editingId, setEditingId] = useState(null)
  const [form, setForm] = useState(EMPTY_FORM)
  const [saving, setSaving] = useState(false)
  const [formError, setFormError] = useState('')

  const [taskTab, setTaskTab] = useState('all')

  const navigate = useNavigate()
  const { theme, toggleTheme } = useTheme()
  const branding = useBranding()

  const {
    leads,
    allLeads,
    loading,
    page,
    setPage,
    totalCount,
    pageSize,
    ordering,
    search,
    setSearch,
    statusFilter,
    setStatusFilter,
    handleSort,
    reload,
    reloadAll,
  } = useLeads()

  const {
    overdueTasks,
    todayTasks,
    thisWeekTasks,
    sortedTasks,
    completeTask,
  } = useTasks()

  useEffect(() => {
    api
      .get('/me/')
      .then((res) => setUser(res.data))
      .catch(() => setInitialError('خطا در دریافت اطلاعات کاربر'))
      .finally(() => setUserLoading(false))
  }, [])

  function logout() {
    localStorage.removeItem('access')
    localStorage.removeItem('refresh')
    navigate('/login')
  }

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
      await reload()
      await reloadAll()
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
      await reload()
      await reloadAll()
    } catch (err) {
      alert('خطا در حذف سرنخ')
    }
  }

  async function handleExport() {
    try {
      const params = new URLSearchParams()
      params.set('all', 'true')
      if (statusFilter !== 'all') params.set('status', statusFilter)
      if (search.trim()) params.set('search', search.trim())
      params.set('ordering', ordering)

      const res = await api.get(`/crm/leads/?${params.toString()}`)
      const data = Array.isArray(res.data) ? res.data : res.data.results || []
      exportLeadsToCSV(data)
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

  const isLoading = loading || userLoading

  if (isLoading) {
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
      <DashboardHeader
        branding={branding}
        user={user}
        theme={theme}
        onToggleTheme={toggleTheme}
        onLogout={logout}
      />

      <main className="max-w-6xl mx-auto px-4 py-6 space-y-6">
        {initialError && (
          <div className="bg-red-50 dark:bg-red-900/30 border border-red-200 dark:border-red-800 text-red-700 dark:text-red-400 rounded-lg p-4">
            {initialError}
          </div>
        )}

        <KpiCards stats={stats} />

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <StatusBarChart leads={allLeads} />
          <Last7DaysChart leads={allLeads} />
          <ConversionRate leads={allLeads} />
        </div>

        <OverdueBanner
          overdueCount={overdueTasks.length}
          onViewOverdue={() => setTaskTab('overdue')}
        />

        <TasksWidget
          overdueTasks={overdueTasks}
          todayTasks={todayTasks}
          thisWeekTasks={thisWeekTasks}
          sortedTasks={sortedTasks}
          taskTab={taskTab}
          setTaskTab={setTaskTab}
          onComplete={completeTask}
        />

        <div className="bg-white dark:bg-slate-800 rounded-xl shadow-sm p-6">
          <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-3 mb-4">
            <h2 className="text-lg font-semibold text-slate-900 dark:text-slate-100">
              سرنخ‌ها ({leads.length} از {totalCount})
            </h2>

            <LeadsToolbar
              search={search}
              onSearchChange={setSearch}
              statusFilter={statusFilter}
              onStatusChange={setStatusFilter}
              onExport={handleExport}
              onCreate={openCreateModal}
            />
          </div>

          <LeadsTable
            leads={leads}
            allLeadsCount={allLeads.length}
            totalCount={totalCount}
            page={page}
            pageSize={pageSize}
            ordering={ordering}
            onSort={handleSort}
            onEdit={openEditModal}
            onDelete={handleDelete}
            onPageChange={setPage}
          />
        </div>
      </main>

      <LeadFormModal
        open={showModal}
        editingId={editingId}
        form={form}
        setForm={setForm}
        saving={saving}
        error={formError}
        onSubmit={handleSubmit}
        onClose={closeModal}
      />
    </div>
  )
}