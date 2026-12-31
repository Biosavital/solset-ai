import { Printer, X } from 'lucide-react'
import { formatDateTime } from '../../lib/format'
import {
  CHECKLIST_STATUS_LABELS,
  REPORT_STATUS_LABELS,
  anchorSummary,
  formatNumber,
} from '../../lib/engineering'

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

function valueText(value) {
  if (value === null || value === undefined || value === '') return '—'
  if (typeof value === 'object') return JSON.stringify(value)
  return String(value)
}

export default function ReportPrintView({ assessment, report, onClose }) {
  const anchors = anchorSummary(assessment)
  const inputs = Object.entries(report.inputs_snapshot || {})
  const checklist = Object.entries(report.checklist_snapshot || {})
  const statusLabel = REPORT_STATUS_LABELS[report.status] || report.status_display || report.status

  return (
    <div
      dir="rtl"
      className="eng-print-overlay fixed inset-0 z-[70] overflow-y-auto bg-black/50 p-3 sm:p-6"
      role="dialog"
      aria-modal="true"
      aria-label="نمای چاپ گزارش مهندسی"
    >
      <div className="eng-print-toolbar sticky top-0 z-10 mx-auto mb-3 flex max-w-[900px] flex-wrap items-center justify-between gap-2 rounded-xl px-3 py-2 shadow-lg" style={{ background: '#111827' }}>
        <div className="text-xs font-medium" style={{ color: '#f9fafb' }}>
          نمای چاپ گزارش نسخه {formatNumber(report.version)} — {statusLabel}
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
            <h1 className="text-xl font-extrabold mt-1" style={INK}>گزارش ارزیابی مهندسی</h1>
            <p className="text-sm mt-1" style={INK}>{assessment.title}</p>
          </div>
          <div className="text-left">
            <div className="text-xs" style={MUTED}>نسخه گزارش</div>
            <div className="text-2xl font-extrabold" style={INK}>{formatNumber(report.version)}</div>
            <div className="text-xs mt-1 font-bold" style={INK}>{statusLabel}</div>
          </div>
        </header>

        <PrintBlock title="مشخصات ارزیابی">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <Row label="لنگرهای ارزیابی">
              {anchors.length
                ? anchors.map((item) => `${item.label}: ${item.text}`).join(' | ')
                : '—'}
            </Row>
            <Row label="ظرفیت (کیلووات)">{formatNumber(assessment.capacity_kw_snapshot)}</Row>
            <Row label="مهندس مسئول">{assessment.responsible_engineer_name || '—'}</Row>
            <Row label="تأییدکننده">{assessment.assigned_approver_name || '—'}</Row>
            <Row label="ایجاد ارزیابی">{formatDateTime(assessment.created_at)}</Row>
            <Row label="آخرین به‌روزرسانی">{formatDateTime(assessment.updated_at)}</Row>
          </div>
          {assessment.scope_summary && (
            <div className="mt-3">
              <Row label="خلاصه محدوده ارزیابی">
                <span className="whitespace-pre-wrap leading-6">{assessment.scope_summary}</span>
              </Row>
            </div>
          )}
        </PrintBlock>

        <PrintBlock title="خلاصه گزارش">
          <p className="text-sm whitespace-pre-wrap leading-7" style={INK}>
            {report.summary || 'خلاصه‌ای ثبت نشده است.'}
          </p>
          {report.change_note && (
            <p className="text-xs mt-2" style={MUTED}>یادداشت تغییرات: {report.change_note}</p>
          )}
        </PrintBlock>

        <PrintBlock title="فرضیات">
          <p className="text-sm whitespace-pre-wrap leading-7" style={INK}>
            {report.assumptions_snapshot || 'فرضیاتی ثبت نشده است.'}
          </p>
        </PrintBlock>

        <PrintBlock title="ورودی‌های فنی">
          {inputs.length === 0 ? (
            <p className="text-sm" style={MUTED}>ورودی فنی ثبت نشده است.</p>
          ) : (
            <table className="w-full text-sm border-collapse">
              <thead>
                <tr style={{ ...MUTED, ...LINE }}>
                  <th className="text-right py-1.5 px-2 font-medium">پارامتر</th>
                  <th className="text-right py-1.5 px-2 font-medium">مقدار</th>
                </tr>
              </thead>
              <tbody>
                {inputs.map(([key, value]) => (
                  <tr key={key} style={LINE}>
                    <td className="py-1.5 px-2 font-medium" style={INK}>{key}</td>
                    <td className="py-1.5 px-2" style={INK}>{valueText(value)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </PrintBlock>

        <PrintBlock title="چک‌لیست فنی">
          {checklist.length === 0 ? (
            <p className="text-sm" style={MUTED}>آیتمی در چک‌لیست ثبت نشده است.</p>
          ) : (
            <table className="w-full text-sm border-collapse">
              <thead>
                <tr style={{ ...MUTED, ...LINE }}>
                  <th className="text-right py-1.5 px-2 font-medium">آیتم</th>
                  <th className="text-right py-1.5 px-2 font-medium">وضعیت</th>
                  <th className="text-right py-1.5 px-2 font-medium">یادداشت</th>
                </tr>
              </thead>
              <tbody>
                {checklist.map(([key, item]) => (
                  <tr key={key} style={LINE}>
                    <td className="py-1.5 px-2 font-medium" style={INK}>{key}</td>
                    <td className="py-1.5 px-2" style={INK}>
                      {CHECKLIST_STATUS_LABELS[item?.status] || item?.status || '—'}
                    </td>
                    <td className="py-1.5 px-2" style={INK}>{item?.note || '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </PrintBlock>

        <PrintBlock title="گردش تأیید و انتشار">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <Row label="ایجاد نسخه">
              {report.created_by_name || '—'} — {formatDateTime(report.created_at)}
            </Row>
            <Row label="ارسال برای تأیید">
              {report.submitted_by_name ? `${report.submitted_by_name} — ${formatDateTime(report.submitted_at)}` : '—'}
            </Row>
            <Row label="تأیید">
              {report.approved_by_name ? `${report.approved_by_name} — ${formatDateTime(report.approved_at)}` : '—'}
            </Row>
            <Row label="رد">
              {report.rejected_by_name ? `${report.rejected_by_name} — ${formatDateTime(report.rejected_at)}` : '—'}
            </Row>
            <Row label="انتشار">
              {report.published_by_name ? `${report.published_by_name} — ${formatDateTime(report.published_at)}` : '—'}
            </Row>
            <Row label="فایل پیوست گزارش">
              {report.has_file ? (report.file_name || '—') : 'فایلی بارگذاری نشده است.'}
            </Row>
          </div>
          {report.decision_note && (
            <div className="mt-3">
              <Row label="نظر تأییدکننده">
                <span className="whitespace-pre-wrap leading-6">{report.decision_note}</span>
              </Row>
            </div>
          )}
          <p className="text-[11px] mt-4" style={MUTED}>
            این نسخه از سامانه سولست تولید شده است. تأیید و انتشار گزارش تنها توسط نقش‌های مجاز و به‌صورت دستی انجام می‌شود.
          </p>
        </PrintBlock>
      </article>
    </div>
  )
}
