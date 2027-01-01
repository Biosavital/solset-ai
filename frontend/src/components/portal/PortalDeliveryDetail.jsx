import { ArrowRight } from 'lucide-react'
import { faNum, formatJalali } from '../../lib/format'
import PortalUnitsTable from './PortalUnitsTable'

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

export default function PortalDeliveryDetail({ delivery, onBack }) {
  if (!delivery) return null

  const progress = Math.max(0, Math.min(100, Number(delivery.progress_pct) || 0))
  const units = Array.isArray(delivery.units) ? delivery.units : []
  const statusLabel = delivery.status_label || STATUS_LABELS[delivery.status] || delivery.status

  return (
    <div className="space-y-4">
      <div>
        <button
          type="button"
          onClick={onBack}
          className="inline-flex items-center gap-1.5 text-sm px-3 py-1.5 rounded-lg hover:opacity-80"
          style={{
            background: 'var(--surface-alt)',
            color: 'var(--text)',
            border: '1px solid var(--border)',
          }}
        >
          <ArrowRight size={16} aria-hidden="true" />
          بازگشت به لیست تحویل‌ها
        </button>
      </div>

      <div className="rounded-xl shadow-sm p-6 space-y-4" style={CARD_STYLE}>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <div className="text-xs mb-1" style={{ color: 'var(--text-muted)' }}>
              شناسه تحویل
            </div>
            <h2 className="text-lg font-bold">تحویل #{faNum(delivery.id)}</h2>
          </div>
          <span
            className={`text-xs px-2.5 py-1 rounded-full whitespace-nowrap ${
              STATUS_STYLES[delivery.status] || 'bg-gray-100 text-gray-700 dark:bg-slate-700 dark:text-slate-200'
            }`}
          >
            {statusLabel}
          </span>
        </div>

        <div>
          <div className="flex items-center justify-between text-xs mb-1.5" style={{ color: 'var(--text-muted)' }}>
            <span>پیشرفت تحویل</span>
            <span className="font-semibold tabular-nums" style={{ color: 'var(--text)' }}>
              {faNum(progress)}٪
            </span>
          </div>
          <div
            className="w-full rounded-full h-2.5 overflow-hidden"
            style={{ background: 'var(--surface-alt)' }}
            role="progressbar"
            aria-valuenow={progress}
            aria-valuemin={0}
            aria-valuemax={100}
            aria-label="پیشرفت تحویل"
          >
            <div
              className="h-full rounded-full"
              style={{ width: `${progress}%`, background: 'var(--brand)' }}
            />
          </div>
        </div>

        <dl
          className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm pt-4"
          style={{ borderTop: '1px solid var(--border)' }}
        >
          {[
            { label: 'شروع', value: delivery.started_at },
            { label: 'نصب', value: delivery.installed_at },
            { label: 'راه‌اندازی', value: delivery.commissioned_at },
            { label: 'تحویل نهایی', value: delivery.handed_over_at },
          ].map((item) => (
            <div key={item.label}>
              <dt className="text-xs mb-1" style={{ color: 'var(--text-muted)' }}>{item.label}</dt>
              <dd className="font-medium">{fmtDate(item.value)}</dd>
            </div>
          ))}
        </dl>

        {delivery.notes && (
          <div className="pt-4 text-sm" style={{ borderTop: '1px solid var(--border)' }}>
            <div className="text-xs mb-1" style={{ color: 'var(--text-muted)' }}>توضیحات</div>
            <p className="whitespace-pre-wrap leading-7">{delivery.notes}</p>
          </div>
        )}
      </div>

      <div>
        <h3 className="text-sm font-semibold mb-2">
          واحدهای نصب‌شده ({faNum(units.length)})
        </h3>
        <PortalUnitsTable units={units} />
      </div>
    </div>
  )
}
