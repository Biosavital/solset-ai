import { Link } from 'react-router-dom'

export default function DashboardHeader({
  branding,
  user,
  theme,
  onToggleTheme,
  onLogout,
}) {
  const canManageRoles =
    user?.is_superuser || user?.role_permissions?.can_manage_roles

  return (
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
                <div className="text-xs text-white/70">{branding.tagline}</div>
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
                <div className="text-xs text-white/60">{user.tenant_name}</div>
              )}
              {user.role_name && (
                <div className="text-xs text-white/70 mt-0.5">
                  {user.role_name}
                </div>
              )}
            </Link>
          )}
          <button
            onClick={onToggleTheme}
            className="text-sm bg-white/10 hover:bg-white/20 text-white px-3 py-1.5 rounded-lg transition-colors"
            title={theme === 'dark' ? 'حالت روشن' : 'حالت تیره'}
          >
            {theme === 'dark' ? '☀️' : '🌙'}
          </button>
          {canManageRoles && (
            <Link
              to="/settings/roles"
              className="text-sm bg-white/10 hover:bg-white/20 text-white px-3 py-1.5 rounded-lg transition-colors"
              title="مدیریت نقش‌ها"
            >
              ⚙️
            </Link>
          )}
          <Link
            to="/team"
            className="text-sm bg-white/10 hover:bg-white/20 text-white px-3 py-1.5 rounded-lg transition-colors"
          >
            تیم
          </Link>
          <button
            onClick={onLogout}
            className="text-sm bg-white/10 hover:bg-white/20 text-white px-3 py-1.5 rounded-lg transition-colors"
          >
            خروج
          </button>
        </div>
      </div>
    </header>
  )
}