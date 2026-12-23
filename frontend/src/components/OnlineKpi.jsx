export default function OnlineKpi({ count }) {
  return (
    <div className="rounded-2xl p-5 flex items-center gap-4 shadow-sm"
         style={{ background: 'var(--surface)' }}>
      <div className="relative">
        <div className="w-11 h-11 rounded-xl flex items-center justify-center text-xl"
             style={{ background: '#16a34a20', color: '#16a34a' }}>🟢</div>
        <span className="absolute -top-0.5 -right-0.5 w-3 h-3 rounded-full bg-green-500 animate-pulse" />
      </div>
      <div>
        <div className="text-2xl font-bold" style={{ color: 'var(--text)' }} dir="ltr">{count}</div>
        <div className="text-xs" style={{ color: 'var(--text-muted)' }}>آنلاین (۱۵ دقیقه اخیر)</div>
      </div>
    </div>
  )
}