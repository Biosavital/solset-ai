import { Truck } from 'lucide-react'
import { faNum } from '../../lib/format'

const STATE_COLORS = {
  planned: '#64748b',
  in_progress: '#2563eb',
  installed: '#6366f1',
  commissioned: '#0891b2',
  handed_over: '#16a34a',
  on_hold: '#d97706',
  cancelled: '#dc2626',
}

export default function DeliveryStatusBar({ counts = [] }) {
  const rows = Array.isArray(counts) ? counts : []
  const max = Math.max(1, ...rows.map((row) => Number(row.count) || 0))
  const total = rows.reduce((acc, row) => acc + (Number(row.count) || 0), 0)

  return (
    <section className="ui-card p-5" aria-label="وضعیت تحویل‌ها">
      <header className="flex items-center justify-between gap-2 mb-4">
        <h2 className="text-base font-bold flex items-center gap-2" style={{ color: 'var(--text)' }}>
          <Truck size={18} style={{ color: 'var(--brand)' }} aria-hidden="true" />
          وضعیت تحویل‌ها
        </h2>
        <span className="text-xs" style={{ color: 'var(--text-muted)' }}>
          کل: {faNum(total)}
        </span>
      </header>

      {!rows.length ? (
        <div className="py-8 text-center text-sm" style={{ color: 'var(--text-muted)' }}>
          تحویلی ثبت نشده است.
        </div>
      ) : (
        <div className="space-y-3">
          {rows.map((row) => {
            const count = Number(row.count) || 0
            const width = max > 0 ? Math.round((count / max) * 100) : 0
            const color = STATE_COLORS[row.status] || 'var(--brand)'
            return (
              <div key={row.status}>
                <div className="flex items-center justify-between gap-2 text-xs mb-1">
                  <span style={{ color: 'var(--text)' }}>
                    {row.label || row.status}
                  </span>
                  <span
                    className="font-semibold tabular-nums"
                    style={{ color: 'var(--text)' }}
                  >
                    {faNum(count)}
                  </span>
                </div>
                <div
                  className="w-full rounded-full overflow-hidden"
                  style={{ background: 'var(--surface-2)', height: 8 }}
                  role="progressbar"
                  aria-valuenow={count}
                  aria-valuemin={0}
                  aria-valuemax={max}
                  aria-label={`${row.label || row.status}: ${count}`}
                >
                  <div
                    className="h-full rounded-full transition-all"
                    style={{ width: `${width}%`, background: color }}
                  />
                </div>
              </div>
            )
          })}
        </div>
      )}
    </section>
  )
}
