import { useCallback, useEffect, useState } from 'react'
import {
  Activity, AlertCircle, FolderKanban, RefreshCw, TrendingUp, Wallet, Zap,
} from 'lucide-react'
import api from '../../api/client'
import { Skeleton, StatCard } from '../widgets/Widgets'
import CapacityDonut from './CapacityDonut'
import DeliveryStatusBar from './DeliveryStatusBar'
import PortfolioFunnelCard from './PortfolioFunnelCard'

function OverviewSkeleton() {
  return (
    <section className="space-y-4" aria-busy="true" aria-label="در حال بارگذاری داشبورد مدیریتی">
      <div className="flex items-center justify-between gap-2">
        <Skeleton className="h-5 w-40" />
        <Skeleton className="h-8 w-24" />
      </div>
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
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
            <Skeleton className="h-36 w-full" />
          </div>
        ))}
      </div>
      <div className="ui-card p-5 space-y-3">
        <Skeleton className="h-5 w-40" />
        <Skeleton className="h-28 w-full" />
      </div>
    </section>
  )
}

export default function ManagementOverview() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const load = useCallback(() => {
    setLoading(true)
    setError('')
    return api.get('/dashboard/management/overview/')
      .then(({ data: payload }) => setData(payload))
      .catch(() => setError('خطا در بارگذاری داشبورد مدیریتی'))
      .finally(() => setLoading(false))
  }, [])

  useEffect(() => {
    load()
  }, [load])

  if (loading && !data) return <OverviewSkeleton />

  if (error && !data) {
    return (
      <section className="ui-card p-8 text-center" role="alert">
        <div
          className="w-12 h-12 rounded-full flex items-center justify-center mx-auto mb-3"
          style={{ background: 'var(--danger-soft)', color: 'var(--danger)' }}
        >
          <AlertCircle size={24} aria-hidden="true" />
        </div>
        <p className="text-sm font-medium" style={{ color: 'var(--text)' }}>{error}</p>
        <button type="button" onClick={load} disabled={loading} className="ui-btn ui-btn-primary mt-4">
          <RefreshCw size={16} className={loading ? 'animate-spin' : ''} aria-hidden="true" />
          تلاش دوباره
        </button>
      </section>
    )
  }

  if (!data) return null

  const portfolio = data.portfolio || {}
  const capacity = data.capacity || {}
  const deliveryCounts = data.delivery?.counts || []
  const stages = data.funnel?.stages || []

  return (
    <section className="space-y-4" aria-label="داشبورد مدیریتی">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-base font-bold" style={{ color: 'var(--text)' }}>
            داشبورد مدیریتی
          </h2>
          <p className="text-xs mt-0.5" style={{ color: 'var(--text-muted)' }}>
            نمای کلی پرتفوی، ظرفیت و تحویل‌ها
          </p>
        </div>
        <button
          type="button"
          onClick={load}
          disabled={loading}
          className="ui-btn ui-btn-ghost"
          aria-label="به‌روزرسانی داشبورد مدیریتی"
        >
          <RefreshCw size={14} className={loading ? 'animate-spin' : ''} aria-hidden="true" />
          به‌روزرسانی
        </button>
      </div>

      {error && (
        <div
          role="alert"
          className="rounded-xl px-4 py-3 text-sm flex items-center gap-2"
          style={{ background: 'var(--danger-soft)', color: 'var(--danger)' }}
        >
          <AlertCircle size={16} aria-hidden="true" />
          {error}
        </div>
      )}

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
        <StatCard
          label="پروژه‌های فعال"
          value={Number(portfolio.active_projects) || 0}
          icon={FolderKanban}
          tone="brand"
        />
        <StatCard
          label="ارزش قراردادها"
          value={Number(portfolio.contracts_value) || 0}
          icon={Wallet}
          tone="success"
        />
        <StatCard
          label="ارزش خط لوله"
          value={Number(portfolio.pipeline_value) || 0}
          icon={TrendingUp}
          tone="info"
        />
        <StatCard
          label="ظرفیت کل (کیلووات)"
          value={Number(portfolio.total_capacity_kw) || 0}
          icon={Zap}
          tone="warning"
        />
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
        <CapacityDonut
          byProject={capacity.by_project || []}
          totalKw={capacity.total_kw}
        />
        <DeliveryStatusBar counts={deliveryCounts} />
      </div>

      <PortfolioFunnelCard stages={stages} />
    </section>
  )
}
