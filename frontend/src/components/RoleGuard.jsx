import { Navigate } from "react-router-dom"
import { useAuth } from "../context/AuthContext"

/**
 * RoleGuard — محافظ دسترسی
 * 
 * Usage:
 *   <RoleGuard permission="can_manage_users"><Team /></RoleGuard>
 *   <RoleGuard superuserOnly><Settings /></RoleGuard>
 */
export default function RoleGuard({ children, permission, superuserOnly = false }) {
  const { user, loading } = useAuth()

  if (loading) {
    return (
      <div dir="rtl" className="p-8 text-center text-slate-500 dark:text-slate-400">
        در حال بررسی دسترسی...
      </div>
    )
  }

  if (!user) return <Navigate to="/login" replace />

  // Superuser always has access
  if (user.is_superuser) return children

  // superuserOnly strict check
  if (superuserOnly) return <AccessDenied />

  // Permission-based check
  if (permission) {
    const perms = user.role_permissions || {}
    if (perms[permission] === true) return children
  }

  return <AccessDenied />
}

function AccessDenied() {
  return (
    <div dir="rtl" className="min-h-screen bg-slate-100 dark:bg-slate-900 flex items-center justify-center p-8">
      <div className="bg-white dark:bg-slate-800 rounded-xl shadow-sm p-8 max-w-md text-center">
        <div className="text-5xl mb-4">🔒</div>
        <h1 className="text-xl font-bold text-red-600 dark:text-red-400 mb-2">
          دسترسی محدود
        </h1>
        <p className="text-slate-600 dark:text-slate-400 text-sm mb-6">
          شما به این صفحه دسترسی ندارید. برای دسترسی با مدیر سیستم تماس بگیرید.
        </p>
        <a
          href="/dashboard"
          className="inline-block bg-blue-600 hover:bg-blue-700 text-white text-sm px-4 py-2 rounded-lg"
        >
          بازگشت به داشبورد
        </a>
      </div>
    </div>
  )
}
