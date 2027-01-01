import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  AlertCircle, History, Plus, RefreshCw, Settings as SettingsIcon, UserPlus,
  CheckCircle2, Sparkles,
} from 'lucide-react'
import api from '../api/client'
import { useAuth } from '../context/AuthContext'
import { useBranding } from '../hooks/useBranding'
import { getViewConfig, getViewMeta, STAT_DEFS } from '../lib/roleViews'
import { can, canAny } from '../lib/permissions'
import { TimeWeatherCard } from '../components/widgets/TimeWeather'
import { Skeleton, StatCard } from '../components/widgets/Widgets'
import BlockRenderer from '../components/home/BlockRenderer'
import InquiryFunnel from '../components/dashboard/InquiryFunnel'
import ManagementOverview from '../components/dashboard/ManagementOverview'

function QuickActions({ actions, user }) {
  const items = []
  if (actions.includes('new_lead') && can(user, 'can_create_project')) {
    items.push({ to: '/leads/new', label: 'سرنخ جدید', icon: Plus, primary: true })
  }
  if (actions.includes('invite') && can(user, 'can_invite_client')) {
    items.push({ to: '/clients', label: 'دعوت کارفرما', icon: UserPlus })
  }
  if (actions.includes('settings') && can(user, 'can_manage_roles')) {
    items.push({ to: '/settings?tab=branding', label: 'تنظیمات و برندینگ', icon: SettingsIcon })
  }
  if (actions.includes('audit_logs') && can(user, 'can_view_audit_log')) {
    items.push({ to: '/audit-logs', label: 'لاگ ممیزی', icon: History })
  }
  if (!items.length) return null
  return (
    <div className="flex flex-wrap gap-2 mt-4">
      {items.map(({ to, label, icon: Icon, primary }) => (
        <Link key={to} to={to} className={primary ? 'ui-btn ui-btn-primary' : 'ui-btn ui-btn-ghost'}>
          <Icon size={16} aria-hidden="true" />
          {label}
        </Link>
      ))}
    </div>
  )
}

function LoadingState() {
  return (
    <div className="space-y-5" aria-busy="true" aria-label="در حال بارگذاری داشبورد">
      <div className="grid grid-cols-1 lg:grid-cols-[1.4fr_1fr] gap-4">
        <div className="ui-card p-5 space-y-3">
          <Skeleton className="h-5 w-32" />
          <Skeleton className="h-8 w-56" />
          <Skeleton className="h-4 w-full max-w-md" />
        </div>
        <div className="ui-card p-5">
          <Skeleton className="h-16 w-full" />
        </div>
      </div>
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        {Array.from({ length: 4 }).map((_, i) => (
          <div key={i} className="ui-card p-4 flex items-center gap-3">
            <Skeleton className="w-10 h-10 rounded-xl" />
            <div className="flex-1 space-y-2">
              <Skeleton className="h-3 w-16" />
              <Skeleton className="h-5 w-10" />
            </div>
          </div>
        ))}
      </div>
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
        {Array.from({ length: 2 }).map((_, i) => (
          <div key={i} className="ui-card p-5 space-y-3">
            <Skeleton className="h-5 w-40" />
            <Skeleton className="h-24 w-full" />
          </div>
        ))}
      </div>
    </div>
  )
}

export default function RoleHome() {
  const { user } = useAuth()
  const branding = useBranding()
  const [overview, setOverview] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [actionError, setActionError] = useState('')
  const [busyKey, setBusyKey] = useState('')

  const load = useCallback(() => {
    setLoading(true)
    setError('')
    return api.get('/me/overview/')
      .then(({ data }) => setOverview(data))
      .catch(() => setError('خطا در بارگذاری اطلاعات داشبورد. لطفاً دوباره تلاش کنید.'))
      .finally(() => setLoading(false))
  }, [])

  useEffect(() => { load() }, [load])

  const view = overview?.view || user?.role_home || 'general'
  const config = getViewConfig(view)
  const meta = getViewMeta(view)

  async function handleAction(code, action, label) {
    const isReject = String(action).includes('reject')
    if (isReject && !window.confirm(`${label} برای پروژه ${code}؟`)) return
    setBusyKey(`${code}:${action}`)
    setActionError('')
    setNotice('')
    try {
      await api.post(`/projects/${code}/transition/`, { action })
      setNotice(`${label} برای پروژه ${code} با موفقیت ثبت شد.`)
      await load()
    } catch (err) {
      const detail = err.response?.data?.detail || err.response?.data?.non_field_errors?.[0]
      setActionError(detail || 'ثبت اقدام ناموفق بود.')
    } finally {
      setBusyKey('')
    }
  }

  if (loading && !overview) return <LoadingState />

  if (error && !overview) {
    return (
      <div className="ui-card p-8 text-center max-w-lg mx-auto" role="alert">
        <div
          className="w-12 h-12 rounded-full flex items-center justify-center mx-auto mb-3"
          style={{ background: 'var(--danger-soft)', color: 'var(--danger)' }}
        >
          <AlertCircle size={24} aria-hidden="true" />
        </div>
        <p className="text-sm font-medium" style={{ color: 'var(--text)' }}>{error}</p>
        <button type="button" onClick={load} className="ui-btn ui-btn-primary mt-4">
          <RefreshCw size={16} aria-hidden="true" />
          تلاش دوباره
        </button>
      </div>
    )
  }

  const stats = overview?.stats || {}
  const statKeys = config.stats.filter((k) => stats[k] !== undefined && stats[k] !== null)
  const displayName = user?.full_name || user?.email?.split('@')[0] || 'کاربر'
  const roleName = user?.role_name || (user?.is_superuser ? 'مدیر سیستم' : '')
  const description = user?.role_description || config.subtitle

  return (
    <div className="space-y-5">
      {/* Hero: greeting + view identity + time/weather */}
      <div className="grid grid-cols-1 lg:grid-cols-[1.4fr_1fr] gap-4 items-stretch">
        <section
          className="ui-card p-5 relative overflow-hidden flex flex-col justify-center"
          style={{
            backgroundImage: 'linear-gradient(135deg, var(--brand-soft), transparent 62%)',
          }}
        >
          <div className="flex items-center gap-2 flex-wrap">
            <span
              className="inline-flex items-center gap-1.5 text-xs font-bold px-2.5 py-1 rounded-full"
              style={{ background: 'var(--brand)', color: 'var(--brand-contrast)' }}
            >
              <meta.icon size={14} aria-hidden="true" />
              {config.title}
            </span>
            {roleName && (
              <span
                className="text-xs font-semibold px-2.5 py-1 rounded-full"
                style={{ background: 'var(--surface-2)', color: 'var(--text-muted)', border: '1px solid var(--border)' }}
              >
                نقش: {roleName}
              </span>
            )}
            {branding?.name && (
              <span className="text-xs" style={{ color: 'var(--text-muted)' }}>
                {branding.name}
              </span>
            )}
          </div>
          <h1 className="text-2xl font-extrabold mt-3" style={{ color: 'var(--text)' }}>
            سلام، {displayName} 👋
          </h1>
          <p className="text-sm mt-1.5 max-w-xl leading-6" style={{ color: 'var(--text-muted)' }}>
            {description}
          </p>
          <QuickActions actions={config.actions || []} user={user} />
        </section>

        <TimeWeatherCard />
      </div>

      {notice && (
        <div
          role="status"
          className="rounded-xl px-4 py-3 text-sm flex items-center gap-2"
          style={{ background: 'var(--success-soft)', color: 'var(--success)' }}
        >
          <CheckCircle2 size={16} aria-hidden="true" />
          {notice}
        </div>
      )}
      {actionError && (
        <div
          role="alert"
          className="rounded-xl px-4 py-3 text-sm flex items-center gap-2"
          style={{ background: 'var(--danger-soft)', color: 'var(--danger)' }}
        >
          <AlertCircle size={16} aria-hidden="true" />
          {actionError}
        </div>
      )}

      {loading && overview && (
        <div className="text-xs flex items-center gap-2" style={{ color: 'var(--text-muted)' }}>
          <RefreshCw size={13} className="animate-spin" aria-hidden="true" />
          در حال به‌روزرسانی...
        </div>
      )}

      {/* Stat cards */}
      {statKeys.length > 0 && (
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 2xl:grid-cols-6 gap-3">
          {statKeys.map((key) => {
            const def = STAT_DEFS[key]
            if (!def) return null
            const raw = stats[key]
            const value = def.suffix ? Math.round(Number(raw)) : raw
            return (
              <StatCard
                key={key}
                label={def.label}
                value={value}
                suffix={def.suffix}
                icon={def.icon}
                tone={def.tone}
                to={def.to}
              />
            )
          })}
        </div>
      )}

      {/* DEV-06: inquiry funnel + capacity widget */}
      {canAny(user, ['can_create_project', 'can_edit_project']) && <InquiryFunnel />}

      {/* DEV-09: management overview (per-tenant) */}
      {can(user, 'can_view_all_projects') && <ManagementOverview />}

      {/* Role-specific blocks */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-4 items-start">
        {(config.blocks || []).map((block, idx) => (
          <BlockRenderer
            key={`${block.type}-${idx}`}
            block={block}
            data={overview}
            onAction={handleAction}
            busyKey={busyKey}
          />
        ))}
      </div>

      {(!config.blocks || config.blocks.length === 0) && (
        <div className="ui-card p-8 text-center">
          <Sparkles size={22} className="mx-auto mb-2" style={{ color: 'var(--brand)' }} aria-hidden="true" />
          <p className="text-sm" style={{ color: 'var(--text-muted)' }}>
            نمای استاندارد این نقش به‌زودی فعال می‌شود.
          </p>
        </div>
      )}
    </div>
  )
}
