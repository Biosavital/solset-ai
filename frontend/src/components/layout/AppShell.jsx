import { useEffect, useState } from 'react'
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import {
  Briefcase, CalendarClock, ClipboardCheck, FolderKanban, Handshake, History, Layers, LayoutDashboard,
  ListChecks, LogOut, MapPin, Menu, Moon, Settings, ShieldCheck, Sun, Ticket, TrendingUp,
  UserCircle, Users, Wrench, X,
} from 'lucide-react'
import { useAuth } from '../../context/AuthContext'
import { useTheme } from '../../context/ThemeContext'
import { useBranding } from '../../hooks/useBranding'
import { visibleNav } from '../../lib/permissions'
import { initials } from '../../lib/format'
import { TimeWeatherChip } from '../widgets/TimeWeather'

const ICONS = {
  dashboard: LayoutDashboard,
  projects: FolderKanban,
  tickets: Ticket,
  meetings: CalendarClock,
  tasks: ListChecks,
  leads: TrendingUp,
  inquiries: ClipboardCheck,
  clients: Handshake,
  team: Users,
  roles: ShieldCheck,
  settings: Settings,
  audit: History,
  sites: MapPin,
  programs: Layers,
  engineering: Wrench,
  briefcase: Briefcase,
}

function BrandMark({ branding, size = 'md' }) {
  const box = size === 'lg' ? 'w-11 h-11 rounded-xl text-lg' : 'w-9 h-9 rounded-lg text-base'
  if (branding?.logo_url) {
    return (
      <img
        src={branding.logo_url}
        alt={branding.name || 'لوگو'}
        className={`${box} object-contain shrink-0`}
        style={{ background: 'var(--surface)', border: '1px solid var(--border)' }}
      />
    )
  }
  return (
    <span
      className={`${box} shrink-0 inline-flex items-center justify-center font-extrabold`}
      style={{ background: 'var(--brand)', color: 'var(--brand-contrast)' }}
      aria-hidden="true"
    >
      {initials(branding?.name || 'سولست').slice(0, 1)}
    </span>
  )
}

function SidebarContent({ user, branding, onNavigate }) {
  const { logout } = useAuth()
  const navigate = useNavigate()
  const sections = visibleNav(user)
  const displayName = user?.full_name || user?.email || 'کاربر'
  const roleName = user?.role_name || (user?.is_superuser ? 'مدیر سیستم' : '')

  function handleLogout() {
    logout()
    navigate('/login', { replace: true })
  }

  return (
    <div className="flex flex-col h-full">
      {/* Brand */}
      <div
        className="px-4 py-4 flex items-center gap-3"
        style={{ borderBottom: '1px solid var(--border)' }}
      >
        <BrandMark branding={branding} size="lg" />
        <div className="min-w-0">
          <div className="font-extrabold text-sm truncate" style={{ color: 'var(--text)' }}>
            {branding?.name || 'سولست'}
          </div>
          {branding?.tagline && (
            <div className="text-[11px] truncate mt-0.5" style={{ color: 'var(--text-muted)' }}>
              {branding.tagline}
            </div>
          )}
        </div>
      </div>

      {/* Navigation */}
      <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-5" aria-label="منوی اصلی">
        {sections.map((section) => (
          <div key={section.title}>
            <div
              className="px-2 mb-1.5 text-[11px] font-semibold tracking-wide"
              style={{ color: 'var(--text-muted)' }}
            >
              {section.title}
            </div>
            <ul className="space-y-1">
              {section.items.map((item) => {
                const Icon = ICONS[item.icon] || LayoutDashboard
                return (
                  <li key={item.to}>
                    <NavLink
                      to={item.to}
                      end={item.end}
                      onClick={onNavigate}
                      className={({ isActive }) =>
                        `relative flex items-center gap-2.5 rounded-xl px-3 py-2.5 text-sm font-medium transition-colors ${
                          isActive ? 'font-bold' : 'hover:bg-[var(--surface-2)]'
                        }`
                      }
                      style={({ isActive }) => ({
                        background: isActive ? 'var(--brand-soft)' : undefined,
                        color: isActive ? 'var(--brand)' : 'var(--text)',
                        textDecoration: 'none',
                      })}
                    >
                      {({ isActive }) => (
                        <>
                          {isActive && (
                            <span
                              className="absolute right-0 top-1/2 -translate-y-1/2 w-1 h-5 rounded-l-full"
                              style={{ background: 'var(--brand)' }}
                              aria-hidden="true"
                            />
                          )}
                          <Icon size={18} strokeWidth={isActive ? 2.4 : 2} aria-hidden="true" />
                          <span className="truncate">{item.label}</span>
                        </>
                      )}
                    </NavLink>
                  </li>
                )
              })}
            </ul>
          </div>
        ))}
      </nav>

      {/* User footer */}
      <div className="p-3" style={{ borderTop: '1px solid var(--border)' }}>
        <div
          className="rounded-xl p-3 flex items-center gap-2.5"
          style={{ background: 'var(--surface-2)' }}
        >
          <span
            className="w-9 h-9 rounded-full inline-flex items-center justify-center text-xs font-bold shrink-0"
            style={{ background: 'var(--brand-soft)', color: 'var(--brand)' }}
            aria-hidden="true"
          >
            {initials(displayName)}
          </span>
          <div className="min-w-0 flex-1">
            <div className="text-xs font-bold truncate" style={{ color: 'var(--text)' }}>
              {displayName}
            </div>
            <div className="text-[11px] truncate" style={{ color: 'var(--text-muted)' }}>
              {roleName || 'کاربر'}
            </div>
          </div>
          <NavLink
            to="/profile"
            onClick={onNavigate}
            className="w-9 h-9 rounded-lg inline-flex items-center justify-center shrink-0 hover:bg-[var(--surface)]"
            style={{ color: 'var(--text-muted)' }}
            title="پروفایل"
            aria-label="پروفایل"
          >
            <UserCircle size={18} aria-hidden="true" />
          </NavLink>
          <button
            type="button"
            onClick={handleLogout}
            className="w-9 h-9 rounded-lg inline-flex items-center justify-center shrink-0 hover:bg-[var(--surface)] cursor-pointer"
            style={{ color: 'var(--danger)' }}
            title="خروج"
            aria-label="خروج"
          >
            <LogOut size={17} aria-hidden="true" />
          </button>
        </div>
      </div>
    </div>
  )
}

export default function AppShell() {
  const { user } = useAuth()
  const { dark, toggle } = useTheme()
  const branding = useBranding()
  const location = useLocation()
  const [drawerOpen, setDrawerOpen] = useState(false)

  useEffect(() => { setDrawerOpen(false) }, [location.pathname])

  useEffect(() => {
    if (!drawerOpen) return undefined
    const onKey = (e) => { if (e.key === 'Escape') setDrawerOpen(false) }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [drawerOpen])

  return (
    <div dir="rtl" className="min-h-screen flex" style={{ background: 'var(--surface-alt)' }}>
      {/* Desktop sidebar (right side in RTL) */}
      <aside
        className="hidden lg:flex flex-col w-[var(--sidebar-w)] shrink-0 h-screen sticky top-0"
        style={{
          background: 'var(--surface)',
          borderLeft: '1px solid var(--border)',
        }}
      >
        <SidebarContent user={user} branding={branding} />
      </aside>

      {/* Mobile drawer */}
      {drawerOpen && (
        <div className="lg:hidden fixed inset-0 z-50" role="dialog" aria-modal="true" aria-label="منوی اصلی">
          <button
            type="button"
            className="absolute inset-0 bg-black/45 cursor-default"
            onClick={() => setDrawerOpen(false)}
            aria-label="بستن منو"
            tabIndex={-1}
          />
          <aside
            className="absolute top-0 right-0 h-full w-[280px] max-w-[85vw] shadow-2xl flex flex-col"
            style={{ background: 'var(--surface)' }}
          >
            <button
              type="button"
              onClick={() => setDrawerOpen(false)}
              className="absolute top-3 left-3 w-9 h-9 rounded-lg inline-flex items-center justify-center cursor-pointer z-10"
              style={{ background: 'var(--surface-2)', color: 'var(--text)' }}
              aria-label="بستن منو"
            >
              <X size={18} aria-hidden="true" />
            </button>
            <SidebarContent
              user={user}
              branding={branding}
              onNavigate={() => setDrawerOpen(false)}
            />
          </aside>
        </div>
      )}

      {/* Main column */}
      <div className="flex-1 min-w-0 flex flex-col">
        <header
          className="sticky top-0 z-30 h-16 flex items-center justify-between gap-2 px-3 sm:px-5"
          style={{
            background: 'color-mix(in srgb, var(--surface) 88%, transparent)',
            backdropFilter: 'blur(10px)',
            borderBottom: '1px solid var(--border)',
          }}
        >
          <div className="flex items-center gap-2 min-w-0">
            <button
              type="button"
              onClick={() => setDrawerOpen(true)}
              className="lg:hidden w-10 h-10 rounded-lg inline-flex items-center justify-center cursor-pointer shrink-0"
              style={{ background: 'var(--surface-2)', color: 'var(--text)' }}
              aria-label="باز کردن منو"
              aria-expanded={drawerOpen}
            >
              <Menu size={20} aria-hidden="true" />
            </button>
            <div className="lg:hidden flex items-center gap-2 min-w-0">
              <BrandMark branding={branding} />
              <span className="font-bold text-sm truncate" style={{ color: 'var(--text)' }}>
                {branding?.name || 'سولست'}
              </span>
            </div>
            <div className="hidden lg:block min-w-0">
              <div className="text-sm font-bold truncate" style={{ color: 'var(--text)' }}>
                {branding?.name || 'سولست'}
              </div>
              <div className="text-[11px]" style={{ color: 'var(--text-muted)' }}>
                {branding?.tagline || 'سامانه مدیریت پروژه‌های انرژی'}
              </div>
            </div>
          </div>

          <div className="flex items-center gap-2 shrink-0">
            <div className="hidden sm:block">
              <TimeWeatherChip />
            </div>
            <button
              type="button"
              onClick={toggle}
              className="w-10 h-10 rounded-lg inline-flex items-center justify-center cursor-pointer"
              style={{ background: 'var(--surface-2)', color: 'var(--text)', border: '1px solid var(--border)' }}
              title={dark ? 'حالت روشن' : 'حالت تیره'}
              aria-label={dark ? 'تغییر به حالت روشن' : 'تغییر به حالت تیره'}
            >
              {dark ? <Sun size={18} aria-hidden="true" /> : <Moon size={18} aria-hidden="true" />}
            </button>
          </div>
        </header>

        <main className="flex-1 w-full max-w-[1440px] mx-auto px-3 sm:px-5 lg:px-6 py-5">
          {/* Mobile time/weather chip lives above page content */}
          <div className="sm:hidden mb-4 flex justify-center">
            <TimeWeatherChip />
          </div>
          <Outlet />
        </main>
      </div>
    </div>
  )
}
