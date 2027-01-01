import { useState } from 'react'
import { CheckCircle2, Printer, Send, XCircle } from 'lucide-react'
import { faNum, formatDateTime } from '../../lib/format'
import {
  VERSION_STATUS_LABELS,
  VERSION_STATUS_STYLES,
  formatDate,
  formatMoneyValue,
} from '../../lib/commercial'
import ApprovalBadge from './ApprovalBadge'
import LineItemsTable from './LineItemsTable'

function MetaItem({ label, children }) {
  return (
    <div>
      <div className="text-[11px]" style={{ color: 'var(--text-muted)' }}>{label}</div>
      <div className="text-xs mt-0.5" style={{ color: 'var(--text)' }}>{children}</div>
    </div>
  )
}

export default function ProposalVersionCard({
  version,
  proposal,
  canWrite = false,
  busy = false,
  isCurrent = false,
  onSubmit,
  onDecide,
  onPrint,
}) {
  const [note, setNote] = useState('')
  const actions = Array.isArray(version.available_actions) ? version.available_actions : []
  const canSubmit = canWrite && actions.includes('submit')
  const canApprove = canWrite && actions.includes('approve')
  const canReject = canWrite && actions.includes('reject')
  const isSubmitted = version.status === 'submitted'
  const awaitingOtherApprover = isSubmitted && canWrite && !canApprove && !canReject
  const approvals = Array.isArray(version.approvals) ? version.approvals : []

  return (
    <article
      className="rounded-xl p-4 space-y-3"
      style={{ background: 'var(--surface)', border: '1px solid var(--border)' }}
    >
      <header className="flex flex-wrap items-start justify-between gap-2">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <span className="ui-chip" style={{ background: 'var(--brand-soft)', color: 'var(--brand)' }}>
              نسخه {faNum(version.version_no)}
            </span>
            <span className={`ui-chip ${VERSION_STATUS_STYLES[version.status] || ''}`}>
              {VERSION_STATUS_LABELS[version.status] || version.status_display || version.status}
            </span>
            {isCurrent && (
              <span className="ui-chip" style={{ background: 'var(--surface-alt)', color: 'var(--text-muted)' }}>
                نسخه جاری
              </span>
            )}
          </div>
          <h3 className="text-sm font-bold mt-2" style={{ color: 'var(--text)' }}>
            {version.title}
          </h3>
          <div className="text-[11px] mt-1 flex flex-wrap gap-x-3 gap-y-1" style={{ color: 'var(--text-muted)' }}>
            <span>ایجاد: {version.created_by_name || '—'} — {formatDateTime(version.created_at)}</span>
            {version.submitted_at && (
              <span>ارسال: {version.submitted_by_name || '—'} — {formatDateTime(version.submitted_at)}</span>
            )}
            {version.decided_at && (
              <span>تصمیم: {version.decided_by_name || '—'} — {formatDateTime(version.decided_at)}</span>
            )}
          </div>
        </div>
        {onPrint && (
          <button
            type="button"
            onClick={() => onPrint(version)}
            className="ui-btn ui-btn-ghost min-h-9 py-1 px-3 text-xs"
          >
            <Printer size={14} aria-hidden="true" />
            چاپ این نسخه
          </button>
        )}
      </header>

      {version.scope_summary && (
        <p className="text-xs whitespace-pre-wrap leading-6" style={{ color: 'var(--text)' }}>
          {version.scope_summary}
        </p>
      )}

      <LineItemsTable items={version.line_items} />

      <div className="grid grid-cols-2 md:grid-cols-4 gap-3 rounded-lg p-3" style={{ background: 'var(--surface-alt)' }}>
        <MetaItem label="مبلغ کل">
          <span className="font-bold">
            {formatMoneyValue(version.total_amount, version.currency, version.currency_display)}
          </span>
        </MetaItem>
        <MetaItem label="ارز">{version.currency_display || version.currency || '—'}</MetaItem>
        <MetaItem label="اعتبار تا">{formatDate(version.valid_until)}</MetaItem>
        <MetaItem label="شرایط پرداخت">
          <span className="whitespace-pre-wrap">{version.payment_terms || '—'}</span>
        </MetaItem>
      </div>

      {(version.decision_note || approvals.length > 0) && (
        <div className="space-y-2">
          {version.decision_note && (
            <div className="text-xs rounded-lg p-2.5 whitespace-pre-wrap" style={{ background: 'var(--surface-alt)', color: 'var(--text)' }}>
              <span className="font-bold">یادداشت تصمیم: </span>
              {version.decision_note}
            </div>
          )}
          {approvals.length > 0 && (
            <div className="space-y-1.5">
              <div className="text-[11px]" style={{ color: 'var(--text-muted)' }}>سوابق تأیید</div>
              {approvals.map((approval) => (
                <ApprovalBadge
                  key={approval.id}
                  decision={approval.decision}
                  decidedByName={approval.decided_by_name}
                  decidedAt={approval.decided_at}
                  note={approval.note}
                />
              ))}
            </div>
          )}
        </div>
      )}

      {awaitingOtherApprover && (
        <p className="text-xs rounded-lg p-2.5" style={{ background: 'var(--warning-soft, var(--surface-alt))', color: 'var(--text-muted)' }}>
          این نسخه در انتظار تصمیم کاربر دیگری است؛ تأیید توسط ایجادکننده پیشنهاد مجاز نیست.
        </p>
      )}

      {(canSubmit || canApprove || canReject) && (
        <div className="pt-2 space-y-2" style={{ borderTop: '1px solid var(--border)' }}>
          {canSubmit && (
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="text-[11px]" style={{ color: 'var(--text-muted)' }}>
                پس از ارسال، نسخه قابل ویرایش نیست و برای تصمیم‌گیری ثبت می‌شود.
              </span>
              <button
                type="button"
                className="ui-btn ui-btn-primary min-h-9 py-1 px-3 text-xs"
                disabled={busy}
                onClick={() => onSubmit?.(version)}
              >
                <Send size={14} aria-hidden="true" />
                ارسال برای تصمیم
              </button>
            </div>
          )}
          {(canApprove || canReject) && (
            <>
              <label className="block text-[11px]" style={{ color: 'var(--text-muted)' }}>
                یادداشت تصمیم (اختیاری)
                <textarea
                  rows={2}
                  className="ui-input mt-1 text-xs"
                  style={{
                    background: 'var(--surface-alt)',
                    color: 'var(--text)',
                    border: '1px solid var(--border)',
                  }}
                  value={note}
                  onChange={(event) => setNote(event.target.value)}
                  placeholder="دلیل تأیید یا رد این نسخه..."
                  disabled={busy}
                />
              </label>
              <div className="flex flex-wrap items-center gap-2">
                {canApprove && (
                  <button
                    type="button"
                    className="ui-btn min-h-9 py-1 px-3 text-xs"
                    style={{ background: 'var(--success)', color: '#ffffff' }}
                    disabled={busy}
                    onClick={() => onDecide?.(version, 'approved', note)}
                  >
                    <CheckCircle2 size={14} aria-hidden="true" />
                    تأیید نسخه
                  </button>
                )}
                {canReject && (
                  <button
                    type="button"
                    className="ui-btn min-h-9 py-1 px-3 text-xs"
                    style={{ background: 'var(--danger)', color: '#ffffff' }}
                    disabled={busy}
                    onClick={() => onDecide?.(version, 'rejected', note)}
                  >
                    <XCircle size={14} aria-hidden="true" />
                    رد نسخه
                  </button>
                )}
                {proposal?.id && (
                  <span className="text-[11px]" style={{ color: 'var(--text-muted)' }}>
                    تصمیم روی پیشنهاد {faNum(proposal.id)}
                  </span>
                )}
              </div>
            </>
          )}
        </div>
      )}
    </article>
  )
}
