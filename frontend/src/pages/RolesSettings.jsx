import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import api from '../api/client'
import { useTheme } from '../hooks/useTheme'
import { useBranding } from '../hooks/useBranding'
import RoleFormModal from '../components/settings/RoleFormModal'

const EMPTY_ROLE = {
  name: '',
  code: '',
  description: '',
  can_view_all_projects: true,
  can_create_project: false,
  can_edit_project: false,
  can_delete_project: false,
  can_communicate_with_client: false,
  can_invite_client: false,
  can_manage_users: false,
  can_manage_roles: false,
  can_view_audit_log: false,
  can_view_all_money: false,
  order: 100,
}

export default function RolesSettings() {
  const [roles, setRoles] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [showModal, setShowModal] = useState(false)
  const [editingId, setEditingId] = useState(null)
  const [form, setForm] = useState(EMPTY_ROLE)
  const [saving, setSaving] = useState(false)
  const [formError, setFormError] = useState('')

  const { theme, toggleTheme } = useTheme()
  const branding = useBranding()

  async function loadRoles() {
    try {
      const res = await api.get('/roles/')
      const data = Array.isArray(res.data) ? res.data : res.data.results || []
      setRoles(data)
    } catch (err) {
      if (err.response?.status === 403) {
        setError('شما اجازه دسترسی به این بخش را ندارید.')
      } else {
        setError('خطا در دریافت نقش‌ها')
      }
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadRoles()
  }, [])

  function openCreateModal() {
    setEditingId(null)
    setForm(EMPTY_ROLE)
    setFormError('')
    setShowModal(true)
  }

  function openEditModal(role) {
    setEditingId(role.id)
    setForm({
      name: role.name,
      code: role.code,
      description: role.description || '',
      can_view_all_projects: role.can_view_all_projects,
      can_create_project: role.can_create_project,
      can_edit_project: role.can_edit_project,
      can_delete_project: role.can_delete_project,
      can_communicate_with_client: role.can_communicate_with_client,
      can_invite_client: role.can_invite_client,
      can_manage_users: role.can_manage_users,
      can_manage_roles: role.can_manage_roles,
      can_view_audit_log: role.can_view_audit_log,
      can_view_all_money: role.can_view_all_money,
      order: role.order,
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
        await api.patch(`/roles/${editingId}/`, form)
      } else {
        await api.post('/roles/', form)
      }
      await loadRoles()
      setShowModal(false)
      setForm(EMPTY_ROLE)
      setEditingId(null)
    } catch (err) {
      if (err.response?.data) {
        const firstKey = Object.keys(err.response.data)[0]
        const msg = err.response.data[firstKey]
        setFormError(Array.isArray(msg) ? msg[0] : String(msg))
      } else {
        setFormError('خطا در ذخیره نقش')
      }
    } finally {
      setSaving(false)
    }
  }

  async function handleDelete(id) {
    if (!window.confirm('این نقش حذف شود؟ کاربران با این نقش، بی‌نقش می‌شوند.')) return
    try {
      await api.delete(`/roles/${id}/`)
      await loadRoles()
    } catch (err) {
      const msg = err.response?.data?.detail || 'خطا در حذف نقش'
      alert(msg)
    }
  }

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
      <header
        className="shadow-sm"
        style={{ backgroundColor: branding.primary_color || '#7F1734' }}
      >
        <div className="max-w-5xl mx-auto px-4 py-3 flex items-center justify-between">
          <Link to="/dashboard" className="text-sm text-white hover:text-white/80">
            ← بازگشت به داشبورد
          </Link>
          <h1 className="text-lg font-bold text-white">مدیریت نقش‌ها</h1>
          <button
            onClick={toggleTheme}
            className="text-sm bg-white/10 hover:bg-white/20 text-white px-3 py-1.5 rounded-lg"
          >
            {theme === 'dark' ? '☀️' : '🌙'}
          </button>
        </div>
      </header>

      <main className="max-w-5xl mx-auto px-4 py-6 space-y-6">
        {error && (
          <div className="bg-red-50 dark:bg-red-900/30 border border-red-200 dark:border-red-800 text-red-700 dark:text-red-400 rounded-lg p-4">
            {error}
          </div>
        )}

        {!error && (
          <div className="bg-white dark:bg-slate-800 rounded-xl shadow-sm p-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold text-slate-900 dark:text-slate-100">
                نقش‌ها ({roles.length})
              </h2>
              <button
                onClick={openCreateModal}
                className="text-white text-sm font-medium px-4 py-2 rounded-lg transition-all hover:brightness-90"
                style={{ backgroundColor: 'var(--brand)' }}
              >
                + نقش جدید
              </button>
            </div>

            {roles.length === 0 ? (
              <p className="text-slate-500 dark:text-slate-400 text-center py-8">
                هیچ نقشی وجود ندارد.
              </p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-slate-200 dark:border-slate-700 text-slate-500 dark:text-slate-400">
                      <th className="text-right py-2 px-2">ترتیب</th>
                      <th className="text-right py-2 px-2">نام</th>
                      <th className="text-right py-2 px-2">کد</th>
                      <th className="text-right py-2 px-2">کاربران</th>
                      <th className="text-right py-2 px-2">نوع</th>
                      <th className="text-right py-2 px-2">عملیات</th>
                    </tr>
                  </thead>
                  <tbody>
                    {roles.map((role) => (
                      <tr
                        key={role.id}
                        className="border-b border-slate-100 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-700/50"
                      >
                        <td className="py-2 px-2 text-slate-600 dark:text-slate-400">
                          {role.order}
                        </td>
                        <td className="py-2 px-2 font-medium text-slate-900 dark:text-slate-100">
                          {role.name}
                        </td>
                        <td
                          className="py-2 px-2 text-slate-500 dark:text-slate-400"
                          dir="ltr"
                        >
                          <code className="text-xs bg-slate-100 dark:bg-slate-700 px-2 py-0.5 rounded">
                            {role.code}
                          </code>
                        </td>
                        <td className="py-2 px-2 text-slate-600 dark:text-slate-400">
                          {role.user_count}
                        </td>
                        <td className="py-2 px-2">
                          {role.is_system ? (
                            <span className="inline-block px-2 py-0.5 rounded-full text-xs bg-purple-100 dark:bg-purple-900/40 text-purple-700 dark:text-purple-300">
                              سیستمی
                            </span>
                          ) : (
                            <span className="inline-block px-2 py-0.5 rounded-full text-xs bg-slate-100 dark:bg-slate-700 text-slate-700 dark:text-slate-300">
                              سفارشی
                            </span>
                          )}
                        </td>
                        <td className="py-2 px-2 whitespace-nowrap">
                          <button
                            onClick={() => openEditModal(role)}
                            className="text-blue-600 dark:text-blue-400 hover:text-blue-800 dark:hover:text-blue-300 text-xs ml-3"
                          >
                            ویرایش
                          </button>
                          {!role.is_system && (
                            <button
                              onClick={() => handleDelete(role.id)}
                              className="text-red-600 dark:text-red-400 hover:text-red-800 dark:hover:text-red-300 text-xs"
                            >
                              حذف
                            </button>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}
      </main>

      <RoleFormModal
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