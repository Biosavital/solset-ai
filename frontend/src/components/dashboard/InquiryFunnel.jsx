import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { AlertTriangle, ArrowLeft, Clock, Inbox, RefreshCw, UserX } from 'lucide-react'
import api from '../../api/client'
import { faNum } from '../../lib/format'
import { formatKw } from '../../lib/inquiryLabels'

const STAGES = [
  { key: 'requested', label: 'درخواست‌ها', color: 'var(--brand)' },
  { key: 'assessed', label: 'ارزیابی‌شده', color: 'var(--success)' },
  { key: 'proposed', label: 'پیشنهادی', color: '#6366f1' },
  { key: 'contracted', label: 'قراردادی', color: 'var(--warning)' },
]

export default function InquiryFunnel() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const { data: payload } = await api.get('/crm/inquiries/funnel/')
      setData(payload)
    } catch {
      setError('خطا در بارگذاری قیف درخواست‌ها')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    load()
  }, [load])

  return (
    <section className="ui-card p-5" aria-label="قیف درخواست‌ها و ظرفیت">
      <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
        <h2 className="text-base font-bold flex items-center gap-2" style={{ color: 'var(--text)' }}>
          <Inbox size={18} style={{ color: 'var(--brand)' }} aria-hidden="true" />
          قیف درخواست‌ها و ظرفیت
        </h2>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={load}
            disabled={loading}
            className="ui-btn ui-btn-ghost"
            aria-label="بروزرسانی قیف"
          >
            <RefreshCw size={14} className={loading ? 'animate-spin' : ''} aria-hidden="true" />
            بروزرسانی
          </button>
          <Link to="/inquiries" className="ui-btn ui-btn-subtle">
            مشاهده درخواست‌ها
            <ArrowLeft size={14} aria-hidden="true" />
          </Link>
        </div>
      </div>

      {!data && loading && (
        <div className="py-6 text-center text-sm" style={{ color: 'var(--text-muted)' }}>
          در حال بارگذاری قیف...
        </div>
      )}

      {!data && error && (
        <div className="py-6 text-center text-sm" role="alert" style={{ color: 'var(--danger)' }}>
          {error}
        </div>
      )}

      {data && (
        <div className="space-y-3">
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
            {STAGES.map((stage) => {
              const item = data.stages?.[stage.key] || { count: 0, capacity_kw: '0' }
              return (
                <div
                  key={stage.key}
                  className="rounded-xl p-3"
                  style={{ background: 'var(--surface-alt)', border: '1px solid var(--border)' }}
                >
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold" style={{ color: 'var(--text-muted)' }}>
                      {stage.label}
                    </span>
                    <span className="w-2 h-2 rounded-full" style={{ background: stage.color }} aria-hidden="true" />
                  </div>
                  <div className="mt-1.5 text-xl font-extrabold" style={{ color: 'var(--text)' }}>
                    {faNum(item.count)}
                  </div>
                  <div className="text-[11px] mt-0.5" style={{ color: 'var(--text-muted)' }}>
                    {formatKw(item.capacity_kw)}
                  </div>
                </div>
              )
            })}
          </div>
          <div className="flex flex-wrap items-center gap-3 text-xs" style={{ color: 'var(--text-muted)' }}>
            <span className="inline-flex items-center gap-1 font-medium text-red-700 dark:text-red-300">
              <AlertTriangle size={13} aria-hidden="true" />
              عقب‌افتاده: {faNum(data.overdue_count)}
            </span>
            <span className="inline-flex items-center gap-1 font-medium text-amber-700 dark:text-amber-300">
              <Clock size={13} aria-hidden="true" />
              در انتظار اطلاعات: {faNum(data.awaiting_info_count)}
            </span>
            <span className="inline-flex items-center gap-1 font-medium">
              <UserX size={13} aria-hidden="true" />
              بدون مسئول: {faNum(data.unassigned_count)}
            </span>
            <span className="font-medium">کل: {faNum(data.total_count)}</span>
          </div>
        </div>
      )}
    </section>
  )
}
