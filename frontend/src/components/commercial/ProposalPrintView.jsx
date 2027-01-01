import { Printer, X } from 'lucide-react'
import { faNum, formatDateTime } from '../../lib/format'
import {
  APPROVAL_DECISION_LABELS,
  VERSION_STATUS_LABELS,
  anchorSummary,
  formatDate,
  formatMoneyValue,
  formatNumber,
  normalizeLineItems,
  proposalCode,
} from '../../lib/commercial'

const INK = { color: '#111827' }
const MUTED = { color: '#6b7280' }
const LINE = { borderBottom: '1px solid #e5e7eb' }

function Row({ label, children }) {
  return (
    <div>
      <div className="text-[11px]" style={MUTED}>{label}</div>
      <div className="text-sm mt-0.5" style={INK}>{children}</div>
    </div>
  )
}

function PrintBlock({ title, children }) {
  return (
    <section className="mt-5">
      <h3 className="text-sm font-bold pb-1.5 mb-2" style={{ ...INK, ...LINE }}>{title}</h3>
      {children}
    </section>
  )
}

export default function ProposalPrintView({ proposal, version, onClose }) {
  const anchors = anchorSummary(proposal)
  const rows = normalizeLineItems(version.line_items)
  const approvals = Array.isArray(version.approvals) ? version.approvals : []
  const statusLabel = VERSION_STATUS_LABELS[version.status] || version.status_display || version.status

  return (
    <div
      dir="rtl"
      className="eng-print-overlay fixed inset-0 z-[70] overflow-y-auto bg-black/50 p-3 sm:p-6"
      role="dialog"
      aria-modal="true"
      aria-label="نمای چاپ پیشنهاد تجاری"
    >
      <div className="eng-print-toolbar sticky top-0 z-10 mx-auto mb-3 flex max-w-[900px] flex-wrap items-center justify-between gap-2 rounded-xl px-3 py-2 shadow-lg" style={{ background: '#111827' }}>
        <div className="text-xs font-medium" style={{ color: '#f9fafb' }}>
          نمای چاپ پیشنهاد {proposalCode(proposal)} — نسخه {faNum(version.version_no)} ({statusLabel})
          <span className="mr-2 text-[11px]" style={{ color: '#d1d5db' }}>
            در پنجره چاپ، «ذخیره به‌صورت PDF» را انتخاب کنید.
          </span>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => window.print()}
            className="inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-bold cursor-pointer"
            style={{ background: '#ffffff', color: '#111827' }}
          >
            <Printer size={15} aria-hidden="true" />
            چاپ / ذخیره PDF
          </button>
          <button
            type="button"
            onClick={onClose}
            className="inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-bold cursor-pointer"
            style={{ background: '#374151', color: '#ffffff' }}
          >
            <X size={15} aria-hidden="true" />
            بستن
          </button>
        </div>
      </div>

      <article
        className="eng-print-sheet mx-auto max-w-[900px] rounded-xl bg-white p-6 sm:p-10 shadow-2xl"
        style={{ background: '#ffffff', ...INK }}
      >
        <header className="flex flex-wrap items-start justify-between gap-3 pb-4" style={LINE}>
          <div>
            <div className="text-[11px] tracking-wide" style={MUTED}>سامانه مدیریت پروژه‌های انرژی سولست</div>
            <h1 className="text-xl font-extrabold mt-1" style={INK}>پیشنهاد تجاری</h1>
            <p className="text-sm mt-1" style={INK}>{version.title}</p>
          </div>
          <div className="text-left">
            <div className="text-xs" style={MUTED}>شماره پیشنهاد / نسخه</div>
            <div className="text-lg font-extrabold" dir="ltr" style={INK}>
              {proposalCode(proposal)} / v{faNum(version.version_no)}
            </div>
            <div className="text-xs mt-1 font-bold" style={INK}>{statusLabel}</div>
          </div>
        </header>

        <PrintBlock title="مشخصات پیشنهاد">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <Row label="لنگرهای پیشنهاد">
              {anchors.length
                ? anchors.map((item) => `${item.label}: ${item.text}`).join(' | ')
                : '—'}
            </Row>
            <Row label="ایجادکننده">{proposal.created_by_name || '—'}</Row>
            <Row label="تاریخ ایجاد">{formatDateTime(proposal.created_at)}</Row>
            <Row label="اعتبار تا">{formatDate(version.valid_until)}</Row>
          </div>
          {version.scope_summary && (
            <div className="mt-3">
              <Row label="خلاصه محدوده">
                <span className="whitespace-pre-wrap leading-6">{version.scope_summary}</span>
              </Row>
            </div>
          )}
        </PrintBlock>

        <PrintBlock title="اقلام پیشنهاد">
          {rows.length === 0 ? (
            <p className="text-sm" style={MUTED}>قلمی ثبت نشده است.</p>
          ) : (
            <table className="w-full text-sm border-collapse">
              <thead>
                <tr style={{ ...MUTED, ...LINE }}>
                  <th className="text-right py-1.5 px-2 font-medium">شرح</th>
                  <th className="text-right py-1.5 px-2 font-medium">تعداد</th>
                  <th className="text-right py-1.5 px-2 font-medium">قیمت واحد</th>
                  <th className="text-right py-1.5 px-2 font-medium">جمع</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((row) => (
                  <tr key={row.key} style={LINE}>
                    <td className="py-1.5 px-2" style={INK}>{row.description || '—'}</td>
                    <td className="py-1.5 px-2" style={INK}>
                      {row.quantity === '' ? '—' : formatNumber(row.quantity)}
                    </td>
                    <td className="py-1.5 px-2" style={INK}>
                      {row.unit_price === '' ? '—' : formatNumber(row.unit_price)}
                    </td>
                    <td className="py-1.5 px-2 font-bold" style={INK}>
                      {row.total === '' ? '—' : formatNumber(row.total)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
          <div className="mt-3 flex flex-wrap justify-between gap-2 text-sm">
            <span style={MUTED}>شرایط پرداخت: {version.payment_terms || '—'}</span>
            <span className="font-extrabold" style={INK}>
              مبلغ کل: {formatMoneyValue(version.total_amount, version.currency, version.currency_display)}
            </span>
          </div>
        </PrintBlock>

        <PrintBlock title="گردش ارسال و تصمیم">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <Row label="ایجاد نسخه">
              {version.created_by_name || '—'} — {formatDateTime(version.created_at)}
            </Row>
            <Row label="ارسال برای تصمیم">
              {version.submitted_by_name ? `${version.submitted_by_name} — ${formatDateTime(version.submitted_at)}` : '—'}
            </Row>
            <Row label="تصمیم">
              {version.decided_by_name
                ? `${version.decided_by_name} — ${formatDateTime(version.decided_at)}`
                : '—'}
            </Row>
            <Row label="نتیجه تصمیم">
              {version.status === 'accepted'
                ? APPROVAL_DECISION_LABELS.approved
                : version.status === 'rejected'
                  ? APPROVAL_DECISION_LABELS.rejected
                  : '—'}
            </Row>
          </div>
          {version.decision_note && (
            <div className="mt-3">
              <Row label="یادداشت تصمیم">
                <span className="whitespace-pre-wrap leading-6">{version.decision_note}</span>
              </Row>
            </div>
          )}
          {approvals.length > 0 && (
            <table className="w-full text-sm border-collapse mt-3">
              <thead>
                <tr style={{ ...MUTED, ...LINE }}>
                  <th className="text-right py-1.5 px-2 font-medium">تصمیم</th>
                  <th className="text-right py-1.5 px-2 font-medium">تصمیم‌گیرنده</th>
                  <th className="text-right py-1.5 px-2 font-medium">زمان</th>
                  <th className="text-right py-1.5 px-2 font-medium">یادداشت</th>
                </tr>
              </thead>
              <tbody>
                {approvals.map((approval) => (
                  <tr key={approval.id} style={LINE}>
                    <td className="py-1.5 px-2" style={INK}>
                      {APPROVAL_DECISION_LABELS[approval.decision] || approval.decision}
                    </td>
                    <td className="py-1.5 px-2" style={INK}>{approval.decided_by_name || '—'}</td>
                    <td className="py-1.5 px-2" style={INK}>{formatDateTime(approval.decided_at)}</td>
                    <td className="py-1.5 px-2" style={INK}>{approval.note || '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
          <p className="text-[11px] mt-4" style={MUTED}>
            این نسخه از سامانه سولست تولید شده است. تأیید پیشنهاد تنها توسط کاربر مجاز غیر از ایجادکننده انجام می‌شود.
          </p>
        </PrintBlock>
      </article>
    </div>
  )
}
