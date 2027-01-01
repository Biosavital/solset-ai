import { faNum } from '../../lib/format'
import { formatKw } from '../../lib/inquiryLabels'

const SLICE_COLORS = [
  '#2563eb',
  '#0891b2',
  '#6366f1',
  '#d97706',
  '#16a34a',
]

export default function CapacityDonut({ byProject = [], totalKw }) {
  const rows = (Array.isArray(byProject) ? byProject : []).map((project, index) => {
    const value = Number(project.kw ?? 0)
    return {
      code: project.code || '',
      name: project.name || project.code || '—',
      kw: Number.isFinite(value) ? Math.max(0, value) : 0,
      color: SLICE_COLORS[index % SLICE_COLORS.length],
    }
  })
  const sum = rows.reduce((acc, row) => acc + row.kw, 0)
  const centerValue = Number(totalKw ?? sum)
  const safeCenter = Number.isFinite(centerValue) ? centerValue : 0

  let running = 0
  const stops = rows
    .filter((row) => row.kw > 0)
    .map((row) => {
      const from = sum > 0 ? (running / sum) * 360 : 0
      running += row.kw
      const to = sum > 0 ? (running / sum) * 360 : 0
      return `${row.color} ${from}deg ${to}deg`
    })
  const gradient = stops.length
    ? `conic-gradient(${stops.join(', ')})`
    : 'conic-gradient(var(--surface-2) 0deg 360deg)'

  return (
    <section className="ui-card p-5" aria-label="ظرفیت به تفکیک پروژه">
      <header className="flex items-center justify-between gap-2 mb-4">
        <h2 className="text-base font-bold" style={{ color: 'var(--text)' }}>
          ظرفیت به تفکیک پروژه
        </h2>
        {totalKw !== undefined && totalKw !== null && (
          <span className="text-xs" style={{ color: 'var(--text-muted)' }}>
            مجموع: {formatKw(totalKw)}
          </span>
        )}
      </header>

      {sum <= 0 ? (
        <div className="py-8 text-center text-sm" style={{ color: 'var(--text-muted)' }}>
          ظرفیتی برای پروژه‌ها ثبت نشده است.
        </div>
      ) : (
        <div className="flex flex-col sm:flex-row items-center gap-5">
          <div
            className="relative w-36 h-36 rounded-full shrink-0"
            dir="ltr"
            style={{ background: gradient }}
            role="img"
            aria-label="نمودار حلقه‌ای ظرفیت به تفکیک پروژه"
          >
            <div
              className="absolute inset-4 rounded-full flex flex-col items-center justify-center text-center px-2"
              style={{ background: 'var(--surface)' }}
            >
              <span className="text-[10px]" style={{ color: 'var(--text-muted)' }}>
                ظرفیت کل
              </span>
              <span
                className="text-base font-extrabold leading-5"
                style={{ color: 'var(--text)', fontVariantNumeric: 'tabular-nums' }}
              >
                {faNum(safeCenter)}
              </span>
              <span className="text-[10px]" style={{ color: 'var(--text-muted)' }}>
                کیلووات
              </span>
            </div>
          </div>

          <ul className="flex-1 w-full space-y-2.5">
            {rows.map((row) => (
              <li
                key={row.code || row.name}
                className="flex items-center justify-between gap-2 text-xs"
              >
                <span className="flex items-center gap-2 min-w-0">
                  <span
                    className="w-2.5 h-2.5 rounded-full shrink-0"
                    style={{ background: row.color }}
                    aria-hidden="true"
                  />
                  <span className="min-w-0">
                    <span className="block truncate" style={{ color: 'var(--text)' }}>
                      {row.name}
                    </span>
                    {row.code && (
                      <span
                        className="block truncate text-[10px] font-mono"
                        style={{ color: 'var(--text-muted)' }}
                        dir="ltr"
                      >
                        {row.code}
                      </span>
                    )}
                  </span>
                </span>
                <span
                  className="shrink-0 text-left font-semibold"
                  style={{ color: 'var(--text)' }}
                >
                  {formatKw(row.kw)}
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  )
}
