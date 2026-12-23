export default function KpiCard({ label, value, icon, accent = 'var(--brand)' }) {
  return (
    <div className="rounded-2xl p-5 flex items-center gap-4 border-r-4 shadow-sm"
         style={{ background: 'var(--surface)', borderRightColor: accent }}>
      <div className="w-11 h-11 rounded-xl flex items-center justify-center text-xl"
           style={{ background: `${accent}20`, color: accent }}>
        {icon}
      </div>
      <div>
        <div className="text-2xl font-bold" style={{ color: 'var(--text)' }} dir="ltr">{value}</div>
        <div className="text-xs" style={{ color: 'var(--text-muted)' }}>{label}</div>
      </div>
    </div>
  )
}