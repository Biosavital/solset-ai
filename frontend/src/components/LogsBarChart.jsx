import { useMemo } from 'react'

export default function LogsBarChart({ logs }) {
  const days = useMemo(() => {
    const out = []
    for (let i = 6; i >= 0; i--) {
      const d = new Date()
      d.setDate(d.getDate() - i)
      const key = d.toISOString().slice(0, 10)
      const count = logs.filter(l => l.created_at.slice(0, 10) === key).length
      out.push({
        label: d.toLocaleDateString('fa-IR', { weekday: 'short' }),
        count,
      })
    }
    return out
  }, [logs])

  const max = Math.max(...days.map(d => d.count), 1)

  return (
    <div className="rounded-2xl p-5 shadow-sm" style={{ background: 'var(--surface)' }}>
      <h2 className="font-bold mb-4" style={{ color: 'var(--text)' }}>فعالیت‌های ۷ روز اخیر</h2>
      <div className="flex items-end justify-between gap-2 h-40">
        {days.map((d, i) => (
          <div key={i} className="flex-1 flex flex-col items-center gap-2">
            <span className="text-xs" style={{ color: 'var(--text-muted)' }} dir="ltr">{d.count}</span>
            <div className="w-full rounded-t-lg transition-all"
                 style={{
                   height: `${(d.count / max) * 100}%`,
                   minHeight: d.count ? '4px' : '0',
                   background: d.count ? 'var(--brand)' : 'var(--border)',
                 }} />
            <span className="text-xs" style={{ color: 'var(--text-muted)' }}>{d.label}</span>
          </div>
        ))}
      </div>
    </div>
  )
}