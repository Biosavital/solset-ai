import { ArrowLeftRight, Ban, CheckCircle2, FileSignature, PlayCircle } from 'lucide-react'
import { CONTRACT_STATUS_LABELS } from '../../lib/commercial'

const TRANSITION_ICONS = {
  active: PlayCircle,
  signed: FileSignature,
  closed: CheckCircle2,
  cancelled: Ban,
}

const TRANSITION_STYLES = {
  active: 'ui-btn ui-btn-primary',
  signed: 'ui-btn ui-btn-primary',
  closed: 'ui-btn ui-btn-ghost',
  cancelled: 'ui-btn ui-btn-ghost',
}

export default function ContractTransitionBar({ transitions = [], onTransition, busy = false, disabled = false }) {
  if (!transitions.length) {
    return (
      <p className="text-xs" style={{ color: 'var(--text-muted)' }}>
        انتقال وضعیت دیگری برای این قرارداد در دسترس نیست.
      </p>
    )
  }
  return (
    <div className="flex flex-wrap items-center gap-2">
      <span className="text-xs inline-flex items-center gap-1.5" style={{ color: 'var(--text-muted)' }}>
        <ArrowLeftRight size={14} aria-hidden="true" />
        انتقال وضعیت:
      </span>
      {transitions.map((target) => {
        const Icon = TRANSITION_ICONS[target] || ArrowLeftRight
        const style = TRANSITION_STYLES[target] || 'ui-btn ui-btn-ghost'
        const isDanger = target === 'cancelled'
        return (
          <button
            key={target}
            type="button"
            className={style}
            disabled={busy || disabled}
            onClick={() => onTransition?.(target)}
            style={isDanger ? { color: 'var(--danger)', borderColor: 'var(--danger)' } : undefined}
          >
            <Icon size={15} aria-hidden="true" />
            انتقال به {CONTRACT_STATUS_LABELS[target] || target}
          </button>
        )
      })}
    </div>
  )
}
