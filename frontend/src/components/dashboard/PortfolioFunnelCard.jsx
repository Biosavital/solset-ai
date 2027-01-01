import { Filter } from 'lucide-react'
import { faNum, faPercent } from '../../lib/format'

const STAGE_COLORS = {
  draft: '#94a3b8',
  pending_pm: '#d97706',
  pending_pmo: '#6366f1',
  approved: '#0891b2',
  published: '#16a34a',
}

export default function PortfolioFunnelCard({ stages = [] }) {
  const rows = Array.isArray(stages) ? stages : []
  const max = Math.max(1, ...rows.map((stage) => Number(stage.count) || 0))
  const total = rows.reduce((acc, stage) => acc + (Number(stage.count) || 0), 0)

  return (
    <section className="ui-card p-5" aria-label="قیف پرتفوی پروژه‌ها">
      <header className="flex items-center justify-between gap-2 mb-4">
        <h2 className="text-base font-bold flex items-center gap-2" style={{ color: 'var(--text)' }}>
          <Filter size={18} style={{ color: 'var(--brand)' }} aria-hidden="true" />
          قیف پرتفوی پروژه‌ها
        </h2>
        <span className="text-xs" style={{ color: 'var(--text-muted)' }}>
          کل: {faNum(total)} پروژه
        </span>
      </header>

      {!rows.length ? (
        <div className="py-8 text-center text-sm" style={{ color: 'var(--text-muted)' }}>
          پروژه‌ای ثبت نشده است.
        </div>
      ) : (
        <div className="space-y-3">
          {rows.map((stage) => {
            const count = Number(stage.count) || 0
            const width = max > 0 ? Math.round((count / max) * 100) : 0
            const share = total > 0 ? (count / total) * 100 : 0
            const color = STAGE_COLORS[stage.key] || 'var(--brand)'
            return (
              <div key={stage.key} className="flex items-center gap-3">
                <span
                  className="w-24 sm:w-32 text-xs shrink-0 truncate"
                  style={{ color: 'var(--text-muted)' }}
                  title={stage.label}
                >
                  {stage.label || stage.key}
                </span>
                <div
                  className="flex-1 rounded-lg overflow-hidden"
                  style={{ background: 'var(--surface-2)', height: 22 }}
                  role="progressbar"
                  aria-valuenow={count}
                  aria-valuemin={0}
                  aria-valuemax={max}
                  aria-label={`${stage.label || stage.key}: ${count}`}
                >
                  <div
                    className="h-full rounded-lg transition-all"
                    style={{
                      width: `${width}%`,
                      minWidth: count > 0 ? 10 : 0,
                      background: color,
                    }}
                  />
                </div>
                <span
                  className="w-24 sm:w-28 text-left text-xs shrink-0 tabular-nums"
                  style={{ color: 'var(--text)' }}
                >
                  <span className="font-semibold">{faNum(count)}</span>
                  <span className="mx-1" style={{ color: 'var(--text-muted)' }} aria-hidden="true">·</span>
                  <span style={{ color: 'var(--text-muted)' }}>{faPercent(share)}</span>
                </span>
              </div>
            )
          })}
        </div>
      )}
    </section>
  )
}
