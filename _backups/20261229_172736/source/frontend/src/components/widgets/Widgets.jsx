import { Link } from 'react-router-dom'
import { Inbox } from 'lucide-react'
import { faNum } from '../../lib/format'

export const TONES = {
  brand: { fg: 'var(--brand)', bg: 'var(--brand-soft)' },
  info: { fg: 'var(--info)', bg: 'var(--info-soft)' },
  success: { fg: 'var(--success)', bg: 'var(--success-soft)' },
  warning: { fg: 'var(--warning)', bg: 'var(--warning-soft)' },
  danger: { fg: 'var(--danger)', bg: 'var(--danger-soft)' },
  muted: { fg: 'var(--text-muted)', bg: 'var(--surface-2)' },
}

export function toneStyle(tone) {
  return TONES[tone] || TONES.muted
}

export function ToneChip({ tone = 'muted', children, className = '', title }) {
  const t = toneStyle(tone)
  return (
    <span
      className={`ui-chip ${className}`}
      style={{ background: t.bg, color: t.fg }}
      title={title}
    >
      {children}
    </span>
  )
}

export function ProgressBar({ value, tone = 'brand', className = '', label }) {
  const pct = Math.max(0, Math.min(100, Number(value) || 0))
  const t = toneStyle(tone)
  return (
    <div
      className={`w-full rounded-full overflow-hidden ${className}`}
      style={{ background: 'var(--surface-2)', height: 7 }}
      role="progressbar"
      aria-valuenow={pct}
      aria-valuemin={0}
      aria-valuemax={100}
      aria-label={label}
    >
      <div
        className="h-full rounded-full transition-all"
        style={{ width: `${pct}%`, background: t.fg }}
      />
    </div>
  )
}

/** Four-phase progress (E/P/C/F) used on project cards. */
export function PhaseProgress({ project, emphasis }) {
  const phases = [
    { key: 'e_progress', letter: 'E', label: 'مهندسی (E)' },
    { key: 'p_progress', letter: 'P', label: 'تدارکات (P)' },
    { key: 'c_progress', letter: 'C', label: 'اجرا (C)' },
    { key: 'f_progress', letter: 'F', label: 'مالی (F)' },
  ]
  return (
    <div className="grid grid-cols-2 gap-x-4 gap-y-2">
      {phases.map((ph) => {
        const { letter, label } = ph
        const value = Number(project[ph.key] || 0)
        const hot = emphasis === letter
        return (
          <div key={letter}>
            <div className="flex items-center justify-between text-[11px] mb-1">
              <span
                className={hot ? 'font-bold' : ''}
                style={{ color: hot ? 'var(--brand)' : 'var(--text-muted)' }}
              >
                {label}
              </span>
              <span
                className="font-semibold"
                style={{ color: hot ? 'var(--brand)' : 'var(--text)', fontVariantNumeric: 'tabular-nums' }}
              >
                {faNum(value)}٪
              </span>
            </div>
            <ProgressBar value={value} tone={hot ? 'brand' : 'muted'} />
          </div>
        )
      })}
    </div>
  )
}

export function StatCard({ label, value, icon: Icon, tone = 'brand', suffix = '', to }) {
  const t = toneStyle(tone)
  const inner = (
    <>
      <div
        className="w-10 h-10 rounded-xl flex items-center justify-center shrink-0"
        style={{ background: t.bg, color: t.fg }}
      >
        {Icon ? <Icon size={19} aria-hidden="true" /> : null}
      </div>
      <div className="min-w-0">
        <div className="text-xs leading-5 truncate" style={{ color: 'var(--text-muted)' }}>
          {label}
        </div>
        <div
          className="text-xl font-extrabold leading-6"
          style={{ color: 'var(--text)', fontVariantNumeric: 'tabular-nums' }}
        >
          {typeof value === 'number' ? faNum(value) : (value ?? '—')}
          {suffix && value !== null && value !== undefined ? suffix : ''}
        </div>
      </div>
    </>
  )
  const className = 'ui-card flex items-center gap-3 p-3.5 transition-shadow'
  if (to) {
    return (
      <Link to={to} className={`${className} hover:shadow-md`} style={{ color: 'inherit', textDecoration: 'none' }}>
        {inner}
      </Link>
    )
  }
  return <div className={className}>{inner}</div>
}

export function SectionCard({ title, subtitle, icon: Icon, action, children }) {
  return (
    <section className="ui-card overflow-hidden flex flex-col">
      <header
        className="flex items-center justify-between gap-3 px-4 py-3.5"
        style={{ borderBottom: '1px solid var(--border)' }}
      >
        <div className="flex items-center gap-2.5 min-w-0">
          {Icon && (
            <span
              className="w-8 h-8 rounded-lg flex items-center justify-center shrink-0"
              style={{ background: 'var(--brand-soft)', color: 'var(--brand)' }}
            >
              <Icon size={16} aria-hidden="true" />
            </span>
          )}
          <div className="min-w-0">
            <h2 className="font-bold text-sm truncate" style={{ color: 'var(--text)' }}>
              {title}
            </h2>
            {subtitle && (
              <p className="text-[11px] mt-0.5 truncate" style={{ color: 'var(--text-muted)' }}>
                {subtitle}
              </p>
            )}
          </div>
        </div>
        {action ? (
          typeof action === 'string' ? null : (
            <Link
              to={action.to}
              className="text-xs font-semibold shrink-0 inline-flex items-center gap-1"
              style={{ color: 'var(--brand)' }}
            >
              {action.label}
              <span aria-hidden="true">←</span>
            </Link>
          )
        ) : null}
      </header>
      <div className="p-2 sm:p-3 flex-1">{children}</div>
    </section>
  )
}

export function EmptyState({ title = 'موردی برای نمایش نیست', hint, icon: Icon = Inbox }) {
  return (
    <div className="flex flex-col items-center justify-center text-center py-8 px-4">
      <span
        className="w-11 h-11 rounded-full flex items-center justify-center mb-2.5"
        style={{ background: 'var(--surface-2)', color: 'var(--text-muted)' }}
      >
        <Icon size={20} aria-hidden="true" />
      </span>
      <p className="text-sm font-medium" style={{ color: 'var(--text)' }}>{title}</p>
      {hint && <p className="text-xs mt-1 max-w-xs" style={{ color: 'var(--text-muted)' }}>{hint}</p>}
    </div>
  )
}

export function ListRow({ children, to, onClick, className = '' }) {
  const base = `block w-full rounded-xl px-3 py-2.5 text-right transition-colors ${className}`
  const style = { color: 'var(--text)' }
  if (to) {
    return (
      <Link
        to={to}
        className={`${base} hover:bg-[var(--surface-2)]`}
        style={{ ...style, textDecoration: 'none' }}
      >
        {children}
      </Link>
    )
  }
  if (onClick) {
    return (
      <button type="button" onClick={onClick} className={`${base} hover:bg-[var(--surface-2)] cursor-pointer`} style={style}>
        {children}
      </button>
    )
  }
  return <div className={base} style={style}>{children}</div>
}

export function Skeleton({ className = '' }) {
  return (
    <div
      className={`animate-pulse rounded-lg ${className}`}
      style={{ background: 'var(--surface-2)' }}
      aria-hidden="true"
    />
  )
}
