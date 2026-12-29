const COLORS = {
  new: '#2563eb',
  contacted: '#d97706',
  qualified: '#16a34a',
  lost: '#dc2626',
}
const LABELS = {
  new: 'جدید',
  contacted: 'تماس گرفته',
  qualified: 'واجد شرایط',
  lost: 'از دست رفته',
}

export default function StatusDonut({ leads }) {
  const counts = { new: 0, contacted: 0, qualified: 0, lost: 0 }
  leads.forEach(l => { if (counts[l.status] !== undefined) counts[l.status]++ })
  const total = leads.length || 1

  let acc = 0
  const stops = Object.entries(counts).map(([k, v]) => {
    const from = (acc / total) * 360
    acc += v
    const to = (acc / total) * 360
    return `${COLORS[k]} ${from}deg ${to}deg`
  }).join(', ')

  return (
    <div className="rounded-2xl p-5 shadow-sm" style={{ background: 'var(--surface)' }}>
      <h2 className="font-bold mb-4" style={{ color: 'var(--text)' }}>وضعیت سرنخ‌ها</h2>
      <div className="flex items-center gap-6">
        <div className="w-32 h-32 rounded-full shrink-0" dir="ltr"
             style={{ background: `conic-gradient(${stops})` }}>
          <div className="w-20 h-20 rounded-full m-auto mt-6 flex items-center justify-center text-xl font-bold"
               style={{ background: 'var(--surface)', color: 'var(--text)' }}>
            {leads.length}
          </div>
        </div>
        <div className="grid gap-2 text-sm">
          {Object.entries(counts).map(([k, v]) => (
            <div key={k} className="flex items-center gap-2">
              <span className="w-3 h-3 rounded-full" style={{ background: COLORS[k] }} />
              <span style={{ color: 'var(--text-muted)' }}>{LABELS[k]}</span>
              <span className="font-bold" style={{ color: 'var(--text)' }} dir="ltr">{v}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}