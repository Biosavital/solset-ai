import { CheckCircle2, XCircle } from 'lucide-react'
import { formatDateTime } from '../../lib/format'
import {
  APPROVAL_DECISION_LABELS,
  APPROVAL_DECISION_STYLES,
} from '../../lib/commercial'

export default function ApprovalBadge({
  decision,
  decidedByName,
  decidedAt,
  note,
  showMeta = true,
}) {
  if (!decision) {
    return (
      <span className="ui-chip" style={{ background: 'var(--surface-alt)', color: 'var(--text-muted)' }}>
        بدون تصمیم
      </span>
    )
  }
  const Icon = decision === 'approved' ? CheckCircle2 : XCircle
  const label = APPROVAL_DECISION_LABELS[decision] || decision
  return (
    <div className="rounded-lg p-2.5" style={{ background: 'var(--surface-alt)', border: '1px solid var(--border)' }}>
      <div className="flex flex-wrap items-center gap-2">
        <span className={`ui-chip inline-flex items-center gap-1 ${APPROVAL_DECISION_STYLES[decision] || ''}`}>
          <Icon size={13} aria-hidden="true" />
          {label}
        </span>
        {showMeta && decidedByName && (
          <span className="text-xs font-medium" style={{ color: 'var(--text)' }}>{decidedByName}</span>
        )}
        {showMeta && decidedAt && (
          <span className="text-[11px]" style={{ color: 'var(--text-muted)' }}>{formatDateTime(decidedAt)}</span>
        )}
      </div>
      {note && (
        <p className="text-xs mt-1.5 whitespace-pre-wrap" style={{ color: 'var(--text-muted)' }}>
          {note}
        </p>
      )}
    </div>
  )
}
