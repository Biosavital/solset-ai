import { Link, Navigate } from 'react-router-dom'
import { ShieldAlert } from 'lucide-react'
import { useAuth } from '../context/AuthContext'

/**
 * RoleGuard — client-side permission gate (UI convenience only; the backend
 * enforces every permission). Supports a single `permission`, `anyOf`,
 * `roleCodes` (role-code allow-list for capability-adjacent read roles), or
 * `superuserOnly`.
 */
export default function RoleGuard({
  children,
  permission,
  anyOf = [],
  roleCodes = [],
  superuserOnly = false,
}) {
  const { user, loading } = useAuth()

  if (loading) {
    return (
      <div dir="rtl" className="p-8 text-center text-sm" style={{ color: 'var(--text-muted)' }}>
        در حال بررسی دسترسی...
      </div>
    )
  }

  if (!user) return <Navigate to="/login" replace />
  if (user.is_superuser) return children
  if (superuserOnly) return <AccessDenied />

  const perms = user.role_permissions || {}
  if (permission && perms[permission] === true) return children
  if (anyOf.length && anyOf.some((p) => perms[p] === true)) return children
  if (roleCodes.length && roleCodes.includes(user.role_code)) return children

  return <AccessDenied />
}

function AccessDenied() {
  return (
    <div className="flex items-center justify-center py-16 px-4">
      <div className="ui-card p-8 max-w-md text-center">
        <div
          className="w-14 h-14 rounded-2xl flex items-center justify-center mx-auto mb-4"
          style={{ background: 'var(--danger-soft)', color: 'var(--danger)' }}
        >
          <ShieldAlert size={26} aria-hidden="true" />
        </div>
        <h1 className="text-lg font-bold mb-2" style={{ color: 'var(--text)' }}>
          دسترسی محدود
        </h1>
        <p className="text-sm leading-6 mb-5" style={{ color: 'var(--text-muted)' }}>
          شما به این صفحه دسترسی ندارید. برای دریافت دسترسی با مدیر فضای کاری تماس بگیرید.
        </p>
        <Link to="/" className="ui-btn ui-btn-primary">
          بازگشت به داشبورد
        </Link>
      </div>
    </div>
  )
}
