import { useCallback, useEffect, useState } from 'react'
import { ChevronLeft, RefreshCw, Truck } from 'lucide-react'
import portalApi from '../../api/portalClient'
import { faNum, formatJalali } from '../../lib/format'
import PortalDeliveryDetail from './PortalDeliveryDetail'

const CARD_STYLE = {
  background: 'var(--surface)',
  border: '1px solid var(--border)',
}

const STATUS_STYLES = {
  planned: 'bg-slate-100 text-slate-700 dark:bg-slate-700 dark:text-slate-200',
  in_progress: 'bg-blue-100 text-blue-800 dark:bg-blue-900/40 dark:text-blue-200',
  installed: 'bg-indigo-100 text-indigo-800 dark:bg-indigo-900/40 dark:text-indigo-200',
  commissioned: 'bg-cyan-100 text-cyan-800 dark:bg-cyan-900/40 dark:text-cyan-200',
  handed_over: 'bg-green-100 text-green-800 dark:bg-green-900/40 dark:text-green-200',
  on_hold: 'bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-200',
  cancelled: 'bg-red-100 text-red-800 dark:bg-red-900/40 dark:text-red-200',
}

const STATUS_LABELS = {
  planned: 'برنامه‌ریزی‌شده',
  in_progress: 'در حال اجرا',
  installed: 'نصب‌شده',
  commissioned: 'راه‌اندازی‌شده',
  handed_over: 'تحویل‌شده',
  on_hold: 'متوقف موقت',
  cancelled: 'لغوشده',
}

const fmtDate = (value) => (value ? formatJalali(value) : '—')

export default function PortalDeliveryList({ code }) {
  const [items, setItems] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [selected, setSelected] = useState(null)
  const [detailLoading, setDetailLoading] = useState(false)

  const load = useCallback(() => {
    setLoading(true)
    setError('')
    return portalApi.get(`/portal/projects/${code}/deliveries/`)
      .then(({ data }) => setItems(Array.isArray(data) ? data : (data.results || [])))
      .catch(() => setError('خطا در بارگذاری تحویل‌ها'))
      .finally(() => setLoading(false))
  }, [code])

  useEffect(() => {
    load()
  }, [load])

  useEffect(() => {
    setSelected(null)
  }, [code])

  function openDetail(delivery) {
    setSelected(delivery)
    setDetailLoading(true)
    portalApi.get(`/portal/projects/${code}/deliveries/${delivery.id}/`)
      .then(({ data }) => setSelected(data))
      .catch(() => {})
      .finally(() => setDetailLoading(false))
  }

  if (selected) {
    return (
      <div className="space-y-2">
        {detailLoading && (
          <div className="text-xs" style={{ color: 'var(--text-muted)' }}>
            در حال به‌روزرسانی جزئیات...
          </div>
        )}
        <PortalDeliveryDetail delivery={selected} onBack={() => setSelected(null)} />
      </div>
    )
  }

  if (loading) {
    return <div className="p-4" style={{ color: 'var(--text-muted)' }}>در حال بارگذاری...</div>
  }

  if (error) {
    return (
      <div
        role="alert"
        className="rounded-xl shadow-sm p-6 text-sm text-center space-y-3"
        style={{ ...CARD_STYLE, color: 'var(--danger)' }}
      >
        <div>{error}</div>
        <button
          type="button"
          onClick={load}
          className="inline-flex items-center gap-1.5 text-sm px-3 py-1.5 rounded-lg hover:opacity-90"
          style={{ background: 'var(--brand)', color: 'var(--brand-contrast)' }}
        >
          <RefreshCw size={14} aria-hidden="true" />
          تلاش دوباره
        </button>
      </div>
    )
  }

  if (!items.length) {
    return (
      <div
        className="rounded-xl shadow-sm p-6 text-sm flex items-center gap-2"
        style={{ ...CARD_STYLE, color: 'var(--text-muted)' }}
      >
        <Truck size={18} aria-hidden="true" />
        هنوز تحویلی برای این پروژه ثبت نشده است.
      </div>
    )
  }

  return (
    <div className="space-y-3">
      {items.map((delivery) => {
        const units = Array.isArray(delivery.units) ? delivery.units : []
        const progress = Math.max(0, Math.min(100, Number(delivery.progress_pct) || 0))
        const statusLabel = delivery.status_label || STATUS_LABELS[delivery.status] || delivery.status
        return (
          <button
            key={delivery.id}
            type="button"
            onClick={() => openDetail(delivery)}
            className="w-full text-right rounded-xl shadow-sm p-4 transition-shadow hover:shadow-md"
            style={CARD_STYLE}
          >
            <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
              <span className="font-semibold text-sm">تحویل #{faNum(delivery.id)}</span>
              <span
                className={`text-xs px-2 py-0.5 rounded-full whitespace-nowrap ${
                  STATUS_STYLES[delivery.status] || 'bg-gray-100 text-gray-700 dark:bg-slate-700 dark:text-slate-200'
                }`}
              >
                {statusLabel}
              </span>
            </div>

            <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs" style={{ color: 'var(--text-muted)' }}>
              <span>پیشرفت: {faNum(progress)}٪</span>
              <span>واحدها: {faNum(units.length)}</span>
              <span>شروع: {fmtDate(delivery.started_at)}</span>
              {delivery.handed_over_at && (
                <span>تحویل نهایی: {fmtDate(delivery.handed_over_at)}</span>
              )}
            </div>

            <div
              className="w-full rounded-full h-2 mt-3 overflow-hidden"
              style={{ background: 'var(--surface-alt)' }}
              role="progressbar"
              aria-valuenow={progress}
              aria-valuemin={0}
              aria-valuemax={100}
              aria-label={`پیشرفت تحویل ${delivery.id}`}
            >
              <div
                className="h-full rounded-full"
                style={{ width: `${progress}%`, background: 'var(--brand)' }}
              />
            </div>

            <div className="mt-2.5 inline-flex items-center gap-1 text-xs" style={{ color: 'var(--brand)' }}>
              مشاهده جزئیات
              <ChevronLeft size={14} aria-hidden="true" />
            </div>
          </button>
        )
      })}
    </div>
  )
}
