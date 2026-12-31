import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import {
  ArrowRight,
  CheckCircle2,
  Download,
  FileText,
  Paperclip,
  Pencil,
  Plus,
  Printer,
  RefreshCw,
  Send,
  ShieldAlert,
  Trash2,
  Upload,
  Wrench,
  XCircle,
} from 'lucide-react'
import api from '../api/client'
import { fetchAll } from '../lib/fetchAll'
import { faNum, formatDateTime } from '../lib/format'
import {
  ATTACHMENT_KIND_LABELS,
  CHECKLIST_STATUS_LABELS,
  REPORT_STATUS_LABELS,
  REPORT_STATUS_STYLES,
  anchorSummary,
  downloadEngineeringFile,
  flattenErrors,
  formatBytes,
  formatNumber,
  memberLabel,
  toList,
} from '../lib/engineering'
import Modal from '../components/engineering/Modal'
import AssessmentForm from '../components/engineering/AssessmentForm'
import ReportPrintView from '../components/engineering/ReportPrintView'

const CARD_STYLE = {
  background: 'var(--surface)',
  border: '1px solid var(--border)',
}

const INPUT_STYLE = {
  background: 'var(--surface-alt)',
  color: 'var(--text)',
  border: '1px solid var(--border)',
}

const CHECKLIST_STATUS_STYLES = {
  ok: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-200',
  missing: 'bg-red-100 text-red-800 dark:bg-red-900/40 dark:text-red-200',
  unknown: 'bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-200',
  not_applicable: 'bg-slate-100 text-slate-600 dark:bg-slate-700 dark:text-slate-300',
}

const REPORT_EXTENSIONS = ['pdf', 'docx']
const ATTACHMENT_EXTENSIONS = ['pdf', 'doc', 'docx', 'xlsx', 'xls', 'png', 'jpg', 'jpeg']
const MAX_UPLOAD_BYTES = 10 * 1024 * 1024

function validateUpload(file, allowedExtensions) {
  if (!file) return ''
  const name = String(file.name || '')
  const dotIndex = name.lastIndexOf('.')
  const ext = dotIndex >= 0 ? name.slice(dotIndex + 1).toLowerCase() : ''
  if (!allowedExtensions.includes(ext)) {
    return `فرمت فایل مجاز نیست. فرمت‌های مجاز: ${allowedExtensions.join('، ')}`
  }
  if (Number(file.size) > MAX_UPLOAD_BYTES) {
    return 'حجم فایل نباید بیش از ۱۰ مگابایت باشد.'
  }
  return ''
}

function displaySnapshotValue(value) {
  if (value === null || value === undefined || value === '') return '—'
  if (typeof value === 'object') return JSON.stringify(value)
  return String(value)
}

function ReportStatusBadge({ status }) {
  return (
    <span className={`ui-chip ${REPORT_STATUS_STYLES[status] || 'bg-slate-100 text-slate-700 dark:bg-slate-700 dark:text-slate-200'}`}>
      {REPORT_STATUS_LABELS[status] || status}
    </span>
  )
}

function InfoItem({ label, children }) {
  return (
    <div>
      <div className="text-[11px]" style={{ color: 'var(--text-muted)' }}>{label}</div>
      <div className="text-sm mt-0.5 font-medium" style={{ color: 'var(--text)' }}>{children}</div>
    </div>
  )
}

function ChecklistStatusBadge({ status }) {
  return (
    <span className={`ui-chip ${CHECKLIST_STATUS_STYLES[status] || CHECKLIST_STATUS_STYLES.unknown}`}>
      {CHECKLIST_STATUS_LABELS[status] || status || '—'}
    </span>
  )
}

function ReportCard({ report, busyKey, onSubmit, onDecision, onPublish, onPrint, onDownload }) {
  const actions = report.available_actions || []
  const submitBusy = busyKey === `report-submit-${report.id}`
  const publishBusy = busyKey === `report-publish-${report.id}`
  const downloadBusy = busyKey === `report-download-${report.id}`
  const inputs = Object.entries(report.inputs_snapshot || {})
  const checklist = Object.entries(report.checklist_snapshot || {})

  return (
    <article className="rounded-xl p-4 space-y-3" style={{ background: 'var(--surface-alt)', border: '1px solid var(--border)' }}>
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          <h3 className="text-sm font-bold" style={{ color: 'var(--text)' }}>
            نسخه {faNum(report.version)}
          </h3>
          <ReportStatusBadge status={report.status} />
          {report.has_file && (
            <span className="ui-chip" style={{ background: 'var(--surface)', border: '1px solid var(--border)', color: 'var(--text-muted)' }}>
              <Paperclip size={12} aria-hidden="true" />
              {report.file_name || 'فایل گزارش'}
            </span>
          )}
        </div>
        <div className="flex flex-wrap items-center gap-1.5">
          {actions.includes('submit') && (
            <button
              type="button"
              onClick={() => onSubmit(report)}
              disabled={submitBusy}
              className="ui-btn ui-btn-primary min-h-9 py-1 px-3 text-xs"
            >
              <Send size={14} aria-hidden="true" />
              {submitBusy ? 'در حال ارسال...' : 'ارسال برای تأیید'}
            </button>
          )}
          {actions.includes('approve') && (
            <button
              type="button"
              onClick={() => onDecision(report, 'approve')}
              className="ui-btn min-h-9 py-1 px-3 text-xs"
              style={{ background: 'var(--success-soft)', color: 'var(--success)' }}
            >
              <CheckCircle2 size={14} aria-hidden="true" />
              تأیید گزارش
            </button>
          )}
          {actions.includes('reject') && (
            <button
              type="button"
              onClick={() => onDecision(report, 'reject')}
              className="ui-btn min-h-9 py-1 px-3 text-xs"
              style={{ background: 'var(--danger-soft)', color: 'var(--danger)' }}
            >
              <XCircle size={14} aria-hidden="true" />
              رد گزارش
            </button>
          )}
          {actions.includes('publish') && (
            <button
              type="button"
              onClick={() => onPublish(report)}
              disabled={publishBusy}
              className="ui-btn ui-btn-primary min-h-9 py-1 px-3 text-xs"
            >
              <Upload size={14} aria-hidden="true" />
              {publishBusy ? 'در حال انتشار...' : 'انتشار گزارش'}
            </button>
          )}
          {report.has_file && (
            <button
              type="button"
              onClick={() => onDownload(report.download_url, report.file_name, `report-download-${report.id}`)}
              disabled={downloadBusy}
              className="ui-btn ui-btn-ghost min-h-9 py-1 px-3 text-xs"
            >
              <Download size={14} aria-hidden="true" />
              {downloadBusy ? 'در حال دریافت...' : 'دانلود فایل'}
            </button>
          )}
          <button
            type="button"
            onClick={() => onPrint(report)}
            className="ui-btn ui-btn-ghost min-h-9 py-1 px-3 text-xs"
          >
            <Printer size={14} aria-hidden="true" />
            نمای چاپ
          </button>
        </div>
      </div>

      <div className="text-[11px] flex flex-wrap gap-x-4 gap-y-1" style={{ color: 'var(--text-muted)' }}>
        <span>ایجاد: {report.created_by_name || '—'} — {formatDateTime(report.created_at)}</span>
        {report.submitted_at && <span>ارسال: {report.submitted_by_name || '—'} — {formatDateTime(report.submitted_at)}</span>}
        {report.approved_at && <span>تأیید: {report.approved_by_name || '—'} — {formatDateTime(report.approved_at)}</span>}
        {report.rejected_at && <span>رد: {report.rejected_by_name || '—'} — {formatDateTime(report.rejected_at)}</span>}
        {report.published_at && <span>انتشار: {report.published_by_name || '—'} — {formatDateTime(report.published_at)}</span>}
      </div>

      <div>
        <div className="text-[11px] mb-1" style={{ color: 'var(--text-muted)' }}>خلاصه گزارش</div>
        <p className="text-sm whitespace-pre-wrap leading-6" style={{ color: 'var(--text)' }}>
          {report.summary || 'خلاصه‌ای ثبت نشده است.'}
        </p>
      </div>

      {report.change_note && (
        <div className="text-xs" style={{ color: 'var(--text-muted)' }}>
          یادداشت تغییرات: <span style={{ color: 'var(--text)' }}>{report.change_note}</span>
        </div>
      )}

      {report.decision_note && (
        <div className="rounded-lg px-3 py-2 text-xs" style={{ background: 'var(--surface)', border: '1px solid var(--border)' }}>
          <div className="font-semibold mb-1" style={{ color: 'var(--text-muted)' }}>نظر تأییدکننده</div>
          <p className="whitespace-pre-wrap" style={{ color: 'var(--text)' }}>{report.decision_note}</p>
        </div>
      )}

      <details className="rounded-lg" style={{ background: 'var(--surface)', border: '1px solid var(--border)' }}>
        <summary className="cursor-pointer px-3 py-2 text-xs font-medium" style={{ color: 'var(--text-muted)' }}>
          فرضیات، ورودی‌ها و چک‌لیست این نسخه (تصویر لحظه‌ای)
        </summary>
        <div className="px-3 pb-3 pt-1 grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
          <div>
            <div className="font-semibold mb-1" style={{ color: 'var(--text-muted)' }}>فرضیات</div>
            <p className="whitespace-pre-wrap leading-5" style={{ color: 'var(--text)' }}>
              {report.assumptions_snapshot || '—'}
            </p>
          </div>
          <div>
            <div className="font-semibold mb-1" style={{ color: 'var(--text-muted)' }}>ورودی‌های فنی</div>
            {inputs.length === 0 ? (
              <p style={{ color: 'var(--text-muted)' }}>—</p>
            ) : (
              <ul className="space-y-1">
                {inputs.map(([key, value]) => (
                  <li key={key} style={{ color: 'var(--text)' }}>
                    <span className="font-medium">{key}:</span>{' '}
                    <span style={{ color: 'var(--text-muted)' }}>{displaySnapshotValue(value)}</span>
                  </li>
                ))}
              </ul>
            )}
          </div>
          <div>
            <div className="font-semibold mb-1" style={{ color: 'var(--text-muted)' }}>چک‌لیست</div>
            {checklist.length === 0 ? (
              <p style={{ color: 'var(--text-muted)' }}>—</p>
            ) : (
              <ul className="space-y-1.5">
                {checklist.map(([key, item]) => (
                  <li key={key} style={{ color: 'var(--text)' }}>
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span className="font-medium">{key}</span>
                      <ChecklistStatusBadge status={item?.status} />
                    </div>
                    {item?.note && (
                      <div className="text-[11px] mt-0.5" style={{ color: 'var(--text-muted)' }}>{item.note}</div>
                    )}
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      </details>
    </article>
  )
}

export default function EngineeringDetailPage() {
  const { id } = useParams()

  const [assessment, setAssessment] = useState(null)
  const [reports, setReports] = useState([])
  const [attachments, setAttachments] = useState([])
  const [members, setMembers] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [actionError, setActionError] = useState('')
  const [busyKey, setBusyKey] = useState('')

  const [editOpen, setEditOpen] = useState(false)
  const [escalateOpen, setEscalateOpen] = useState(false)
  const [escalateTo, setEscalateTo] = useState('')
  const [escalateReason, setEscalateReason] = useState('')
  const [escalateError, setEscalateError] = useState('')
  const [escalating, setEscalating] = useState(false)

  const [reportOpen, setReportOpen] = useState(false)
  const [reportSummary, setReportSummary] = useState('')
  const [reportNote, setReportNote] = useState('')
  const [reportFile, setReportFile] = useState(null)
  const [reportError, setReportError] = useState('')
  const [reportSaving, setReportSaving] = useState(false)
  const [reportInputKey, setReportInputKey] = useState(0)

  const [decision, setDecision] = useState(null)
  const [decisionNote, setDecisionNote] = useState('')
  const [decisionError, setDecisionError] = useState('')
  const [deciding, setDeciding] = useState(false)

  const [attKind, setAttKind] = useState('drawing')
  const [attDescription, setAttDescription] = useState('')
  const [attFile, setAttFile] = useState(null)
  const [attError, setAttError] = useState('')
  const [attSaving, setAttSaving] = useState(false)
  const [attInputKey, setAttInputKey] = useState(0)

  const [printReport, setPrintReport] = useState(null)

  const load = useCallback(async (silent = false) => {
    if (!silent) setLoading(true)
    setError('')
    try {
      const [assessmentRes, reportsRes, attachmentRows, memberRows] = await Promise.all([
        api.get(`/engineering/assessments/${id}/`),
        api.get(`/engineering/assessments/${id}/reports/`),
        fetchAll('/engineering/attachments/', { assessment: id }).catch(() => []),
        fetchAll('/engineering/members/').catch(() => []),
      ])
      setAssessment(assessmentRes.data)
      setReports(toList(reportsRes.data))
      setAttachments(attachmentRows)
      setMembers(memberRows)
    } catch (err) {
      setError(flattenErrors(err, 'خطا در دریافت ارزیابی مهندسی.'))
      if (!silent) setAssessment(null)
    } finally {
      if (!silent) setLoading(false)
    }
  }, [id])

  useEffect(() => {
    load()
  }, [load])

  async function runAction(key, action, successMessage) {
    setBusyKey(key)
    setActionError('')
    setNotice('')
    try {
      await action()
      if (successMessage) setNotice(successMessage)
      await load(true)
      return true
    } catch (err) {
      setActionError(flattenErrors(err, 'عملیات انجام نشد.'))
      return false
    } finally {
      setBusyKey('')
    }
  }

  async function handleSubmitReport(report) {
    await runAction(
      `report-submit-${report.id}`,
      () => api.post(`/engineering/report-versions/${report.id}/submit/`, {}),
      `گزارش نسخه ${faNum(report.version)} برای تأیید ارسال شد.`,
    )
  }

  async function handlePublishReport(report) {
    const confirmed = window.confirm(
      `گزارش نسخه ${report.version} منتشر شود؟ در صورت وجود نسخه منتشرشده قبلی، آن نسخه جایگزین (superseded) می‌شود.`,
    )
    if (!confirmed) return
    await runAction(
      `report-publish-${report.id}`,
      () => api.post(`/engineering/report-versions/${report.id}/publish/`, {}),
      `گزارش نسخه ${faNum(report.version)} منتشر شد.`,
    )
  }

  function openDecision(report, type) {
    setDecision({ report, type })
    setDecisionNote('')
    setDecisionError('')
  }

  async function submitDecision(event) {
    event.preventDefault()
    if (!decision) return
    const comment = decisionNote.trim()
    if (decision.type === 'reject' && !comment) {
      setDecisionError('ثبت دلیل رد گزارش الزامی است.')
      return
    }
    setDeciding(true)
    setDecisionError('')
    try {
      await api.post(
        `/engineering/report-versions/${decision.report.id}/${decision.type}/`,
        { comment },
      )
      const { report, type } = decision
      setDecision(null)
      setDecisionNote('')
      setActionError('')
      setNotice(
        type === 'approve'
          ? `گزارش نسخه ${faNum(report.version)} تأیید شد.`
          : `گزارش نسخه ${faNum(report.version)} رد شد.`,
      )
      await load(true)
    } catch (err) {
      setDecisionError(flattenErrors(err, 'ثبت تصمیم انجام نشد.'))
    } finally {
      setDeciding(false)
    }
  }

  async function handleDownload(url, name, key) {
    setBusyKey(key)
    setActionError('')
    try {
      await downloadEngineeringFile(url, name || 'engineering-file')
    } catch (err) {
      setActionError(flattenErrors(err, 'خطا در دریافت فایل.'))
    } finally {
      setBusyKey('')
    }
  }

  function openReportForm() {
    setReportSummary('')
    setReportNote('')
    setReportFile(null)
    setReportError('')
    setReportInputKey((value) => value + 1)
    setReportOpen(true)
  }

  async function submitReportForm(event) {
    event.preventDefault()
    setReportError('')
    const clientError = validateUpload(reportFile, REPORT_EXTENSIONS)
    if (clientError) {
      setReportError(clientError)
      return
    }
    const formData = new FormData()
    formData.append('summary', reportSummary.trim())
    formData.append('change_note', reportNote.trim())
    if (reportFile) formData.append('file', reportFile)
    setReportSaving(true)
    try {
      await api.post(`/engineering/assessments/${id}/reports/`, formData)
      setReportOpen(false)
      setActionError('')
      setNotice('نسخه پیش‌نویس جدید گزارش ایجاد شد.')
      await load(true)
    } catch (err) {
      setReportError(flattenErrors(err, 'خطا در ایجاد نسخه گزارش.'))
    } finally {
      setReportSaving(false)
    }
  }

  function openEscalate() {
    setEscalateTo(assessment?.escalated_to ? String(assessment.escalated_to) : '')
    setEscalateReason(assessment?.escalation_reason || '')
    setEscalateError('')
    setEscalateOpen(true)
  }

  async function submitEscalation(event) {
    event.preventDefault()
    setEscalateError('')
    if (!escalateTo) {
      setEscalateError('انتخاب مهندس ارشد برای ارجاع الزامی است.')
      return
    }
    if (!escalateReason.trim()) {
      setEscalateError('ثبت دلیل ارجاع الزامی است.')
      return
    }
    setEscalating(true)
    try {
      await api.post(`/engineering/assessments/${id}/escalate/`, {
        escalated_to: Number(escalateTo),
        reason: escalateReason.trim(),
      })
      setEscalateOpen(false)
      setActionError('')
      setNotice('ارجاع ارزیابی به مهندس ارشد ثبت شد.')
      await load(true)
    } catch (err) {
      setEscalateError(flattenErrors(err, 'ثبت ارجاع انجام نشد.'))
    } finally {
      setEscalating(false)
    }
  }

  async function submitAttachment(event) {
    event.preventDefault()
    setAttError('')
    if (!attFile) {
      setAttError('انتخاب فایل پیوست الزامی است.')
      return
    }
    const clientError = validateUpload(attFile, ATTACHMENT_EXTENSIONS)
    if (clientError) {
      setAttError(clientError)
      return
    }
    const formData = new FormData()
    formData.append('assessment', assessment.id)
    formData.append('kind', attKind)
    formData.append('description', attDescription.trim())
    formData.append('file', attFile)
    setAttSaving(true)
    try {
      await api.post('/engineering/attachments/', formData)
      setActionError('')
      setNotice('پیوست با موفقیت بارگذاری شد.')
      setAttKind('drawing')
      setAttDescription('')
      setAttFile(null)
      setAttInputKey((value) => value + 1)
      await load(true)
    } catch (err) {
      setAttError(flattenErrors(err, 'خطا در بارگذاری پیوست.'))
    } finally {
      setAttSaving(false)
    }
  }

  async function deleteAttachment(attachment) {
    const confirmed = window.confirm(`پیوست «${attachment.file_name || attachment.id}» حذف شود؟`)
    if (!confirmed) return
    await runAction(
      `att-delete-${attachment.id}`,
      () => api.delete(`/engineering/attachments/${attachment.id}/`),
      'پیوست حذف شد.',
    )
  }

  const hasOpenReport = useMemo(
    () => reports.some((report) => ['draft', 'pending_approval'].includes(report.status)),
    [reports],
  )

  if (loading && !assessment) {
    return (
      <div dir="rtl" className="p-8 text-center text-sm" style={{ color: 'var(--text-muted)' }}>
        در حال بارگذاری...
      </div>
    )
  }

  if (!assessment) {
    return (
      <div dir="rtl" className="space-y-4">
        <div className="rounded-xl px-4 py-3 text-sm" style={{ background: 'var(--danger-soft)', color: 'var(--danger)' }} role="alert">
          {error || 'ارزیابی مهندسی یافت نشد.'}
        </div>
        <Link to="/engineering" className="text-sm hover:underline" style={{ color: 'var(--brand)' }}>
          بازگشت به ارزیابی‌های مهندسی
        </Link>
      </div>
    )
  }

  const canEdit = Boolean(assessment.can_edit)
  const canEscalate = Boolean(assessment.can_escalate)
  const anchors = anchorSummary(assessment)
  const checklist = Object.entries(assessment.checklist || {})
  const inputs = Object.entries(assessment.inputs || {})
  const escalatedLabel = assessment.escalated_to_name || (assessment.escalated_to ? `#${faNum(assessment.escalated_to)}` : '—')
  const escalationOptions = (() => {
    const list = members.map((member) => ({ ...member }))
    if (
      assessment.escalated_to
      && !list.some((member) => String(member.id) === String(assessment.escalated_to))
    ) {
      list.unshift({ id: assessment.escalated_to, full_name: escalatedLabel, role_code: '' })
    }
    return list
  })()

  return (
    <div dir="rtl" className="space-y-4">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="flex items-start gap-3 min-w-0">
          <Link
            to="/engineering"
            className="w-9 h-9 rounded-lg flex items-center justify-center shrink-0"
            style={{ background: 'var(--surface)', border: '1px solid var(--border)', color: 'var(--text-muted)' }}
            aria-label="بازگشت به ارزیابی‌های مهندسی"
          >
            <ArrowRight size={17} aria-hidden="true" />
          </Link>
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="text-xl font-bold" style={{ color: 'var(--text)' }}>{assessment.title}</h1>
              {assessment.published_report_version && (
                <span className="ui-chip" style={{ background: 'var(--success-soft)', color: 'var(--success)' }}>
                  گزارش منتشرشده: نسخه {faNum(assessment.published_report_version)}
                </span>
              )}
            </div>
            <div className="text-xs mt-1 flex flex-wrap gap-x-3 gap-y-1" style={{ color: 'var(--text-muted)' }}>
              <span>شناسه {faNum(assessment.id)}</span>
              <span>ایجاد: {assessment.created_by_name || '—'} — {formatDateTime(assessment.created_at)}</span>
              <span>آخرین به‌روزرسانی: {formatDateTime(assessment.updated_at)}</span>
            </div>
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button type="button" onClick={() => load()} disabled={loading} className="ui-btn ui-btn-ghost">
            <RefreshCw size={15} aria-hidden="true" />
            بروزرسانی
          </button>
          {canEdit && (
            <button type="button" onClick={() => setEditOpen(true)} className="ui-btn ui-btn-ghost">
              <Pencil size={15} aria-hidden="true" />
              ویرایش
            </button>
          )}
          {canEscalate && (
            <button type="button" onClick={openEscalate} className="ui-btn ui-btn-ghost">
              <ShieldAlert size={15} aria-hidden="true" />
              ارجاع
            </button>
          )}
        </div>
      </div>

      {notice && (
        <div className="rounded-xl px-4 py-3 text-sm" style={{ background: 'var(--success-soft)', color: 'var(--success)' }} role="status">
          {notice}
        </div>
      )}
      {(actionError || (error && assessment)) && (
        <div className="rounded-xl px-4 py-3 text-sm" style={{ background: 'var(--danger-soft)', color: 'var(--danger)' }} role="alert">
          {actionError || error}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <section className="lg:col-span-2 rounded-xl shadow-sm p-5 space-y-4" style={CARD_STYLE}>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-base font-bold flex items-center gap-2" style={{ color: 'var(--text)' }}>
              <Wrench size={17} aria-hidden="true" />
              مشخصات ارزیابی
            </h2>
            {assessment.scope_summary && (
              <span className="text-xs" style={{ color: 'var(--text-muted)' }}>محدوده: {assessment.scope_summary}</span>
            )}
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <InfoItem label="لنگرهای ارزیابی">
              {anchors.length ? (
                <div className="flex flex-wrap gap-1.5">
                  {anchors.map((anchor) => (
                    <span
                      key={anchor.field}
                      className="ui-chip"
                      style={{ background: 'var(--surface-alt)', border: '1px solid var(--border)', color: 'var(--text)' }}
                    >
                      {anchor.label}: {anchor.text}
                    </span>
                  ))}
                </div>
              ) : '—'}
            </InfoItem>
            <InfoItem label="ظرفیت (کیلووات)">
              {assessment.capacity_kw_snapshot === null || assessment.capacity_kw_snapshot === undefined
                ? '—'
                : formatNumber(assessment.capacity_kw_snapshot)}
            </InfoItem>
            <InfoItem label="مهندس مسئول">{assessment.responsible_engineer_name || '—'}</InfoItem>
            <InfoItem label="تأییدکننده گزارش">{assessment.assigned_approver_name || '—'}</InfoItem>
          </div>

          {assessment.scope_summary && (
            <div>
              <div className="text-[11px] mb-1" style={{ color: 'var(--text-muted)' }}>خلاصه محدوده ارزیابی</div>
              <p className="text-sm whitespace-pre-wrap leading-6" style={{ color: 'var(--text)' }}>{assessment.scope_summary}</p>
            </div>
          )}

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <div className="text-[11px] mb-1.5" style={{ color: 'var(--text-muted)' }}>فرضیات</div>
              <p className="text-sm whitespace-pre-wrap leading-6" style={{ color: 'var(--text)' }}>
                {assessment.assumptions || 'فرضیاتی ثبت نشده است.'}
              </p>
            </div>
            <div>
              <div className="text-[11px] mb-1.5" style={{ color: 'var(--text-muted)' }}>ورودی‌های فنی</div>
              {inputs.length === 0 ? (
                <p className="text-sm" style={{ color: 'var(--text-muted)' }}>ورودی فنی ثبت نشده است.</p>
              ) : (
                <div className="rounded-lg overflow-hidden" style={{ border: '1px solid var(--border)' }}>
                  <table className="w-full text-xs">
                    <tbody>
                      {inputs.map(([key, value]) => (
                        <tr key={key} style={{ borderBottom: '1px solid var(--border)' }}>
                          <td className="py-2 px-2.5 font-medium" style={{ color: 'var(--text)' }}>{key}</td>
                          <td className="py-2 px-2.5 text-left" style={{ color: 'var(--text-muted)' }}>{displaySnapshotValue(value)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </div>

          <div>
            <div className="text-[11px] mb-1.5" style={{ color: 'var(--text-muted)' }}>چک‌لیست فنی</div>
            {checklist.length === 0 ? (
              <p className="text-sm" style={{ color: 'var(--text-muted)' }}>آیتمی در چک‌لیست ثبت نشده است.</p>
            ) : (
              <div className="rounded-lg overflow-x-auto" style={{ border: '1px solid var(--border)' }}>
                <table className="w-full text-xs min-w-[520px]">
                  <thead>
                    <tr style={{ color: 'var(--text-muted)', background: 'var(--surface-alt)', borderBottom: '1px solid var(--border)' }}>
                      <th className="text-right py-2 px-3 font-medium">آیتم</th>
                      <th className="text-right py-2 px-3 font-medium">وضعیت</th>
                      <th className="text-right py-2 px-3 font-medium">یادداشت</th>
                    </tr>
                  </thead>
                  <tbody>
                    {checklist.map(([key, item]) => (
                      <tr key={key} style={{ borderBottom: '1px solid var(--border)', color: 'var(--text)' }}>
                        <td className="py-2 px-3 font-medium">{key}</td>
                        <td className="py-2 px-3"><ChecklistStatusBadge status={item?.status} /></td>
                        <td className="py-2 px-3" style={{ color: 'var(--text-muted)' }}>{item?.note || '—'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </section>

        <aside className="space-y-4">
          <section className="rounded-xl shadow-sm p-5 space-y-3" style={CARD_STYLE}>
            <h2 className="text-base font-bold" style={{ color: 'var(--text)' }}>مسئولیت و گردش کار</h2>
            <InfoItem label="مهندس مسئول">{assessment.responsible_engineer_name || '—'}</InfoItem>
            <InfoItem label="تأییدکننده گزارش">{assessment.assigned_approver_name || '—'}</InfoItem>
            <div className="text-xs leading-6 rounded-lg p-3" style={{ background: 'var(--surface-alt)', color: 'var(--text-muted)' }}>
              تأیید و انتشار گزارش فقط توسط تأییدکننده تعیین‌شده با نقش مجاز (CTO، مدیر طرح یا PMO) و به‌صورت دستی انجام می‌شود.
            </div>
          </section>

          <section className="rounded-xl shadow-sm p-5 space-y-2" style={CARD_STYLE}>
            <h2 className="text-base font-bold flex items-center gap-2" style={{ color: 'var(--text)' }}>
              <ShieldAlert size={17} aria-hidden="true" />
              ارجاع به مهندس ارشد
            </h2>
            {assessment.escalated_to ? (
              <div className="space-y-2 text-sm">
                <InfoItem label="ارجاع‌شده به">{escalatedLabel}</InfoItem>
                <InfoItem label="زمان ارجاع">{formatDateTime(assessment.escalated_at)}</InfoItem>
                <div>
                  <div className="text-[11px]" style={{ color: 'var(--text-muted)' }}>دلیل ارجاع</div>
                  <p className="text-sm mt-0.5 whitespace-pre-wrap leading-6" style={{ color: 'var(--text)' }}>
                    {assessment.escalation_reason || '—'}
                  </p>
                </div>
              </div>
            ) : (
              <p className="text-xs" style={{ color: 'var(--text-muted)' }}>
                تاکنون ارجاعی ثبت نشده است.
              </p>
            )}
            {canEscalate && (
              <button type="button" onClick={openEscalate} className="ui-btn ui-btn-ghost min-h-9 py-1 px-3 text-xs">
                <ShieldAlert size={14} aria-hidden="true" />
                {assessment.escalated_to ? 'به‌روزرسانی ارجاع' : 'ثبت ارجاع'}
              </button>
            )}
          </section>
        </aside>
      </div>

      <section className="rounded-xl shadow-sm p-5 space-y-4" style={CARD_STYLE}>
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <h2 className="text-base font-bold flex items-center gap-2" style={{ color: 'var(--text)' }}>
              <FileText size={17} aria-hidden="true" />
              گزارش‌های مهندسی
            </h2>
            <p className="text-xs mt-1" style={{ color: 'var(--text-muted)' }}>
              هر نسخه، فرضیات، ورودی‌ها و چک‌لیست ارزیابی را در لحظه ایجاد تصویر می‌کند. نسخه‌های تأییدشده و منتشرشده قابل چاپ هستند.
            </p>
          </div>
          {canEdit && (
            <button
              type="button"
              onClick={openReportForm}
              disabled={hasOpenReport}
              className="ui-btn ui-btn-primary"
              title={hasOpenReport ? 'ابتدا نسخه پیش‌نویس یا در انتظار تأیید فعلی را تکمیل یا رد کنید.' : undefined}
            >
              <Plus size={16} aria-hidden="true" />
              ایجاد نسخه گزارش
            </button>
          )}
        </div>
        {canEdit && hasOpenReport && (
          <p className="text-[11px]" style={{ color: 'var(--text-muted)' }}>
            برای ایجاد نسخه جدید، ابتدا نسخه پیش‌نویس یا در انتظار تأیید فعلی باید ارسال/تأیید یا رد شود.
          </p>
        )}

        {reports.length === 0 ? (
          <div className="rounded-lg p-6 text-center text-sm" style={{ background: 'var(--surface-alt)', color: 'var(--text-muted)' }}>
            هنوز هیچ نسخه گزارشی برای این ارزیابی ایجاد نشده است.
          </div>
        ) : (
          <div className="space-y-3">
            {reports.map((report) => (
              <ReportCard
                key={report.id}
                report={report}
                busyKey={busyKey}
                onSubmit={handleSubmitReport}
                onDecision={openDecision}
                onPublish={handlePublishReport}
                onPrint={setPrintReport}
                onDownload={handleDownload}
              />
            ))}
          </div>
        )}
      </section>

      <section className="rounded-xl shadow-sm p-5 space-y-4" style={CARD_STYLE}>
        <div>
          <h2 className="text-base font-bold flex items-center gap-2" style={{ color: 'var(--text)' }}>
            <Paperclip size={17} aria-hidden="true" />
            پیوست‌ها ({faNum(attachments.length)})
          </h2>
          <p className="text-xs mt-1" style={{ color: 'var(--text-muted)' }}>
            نقشه‌ها، عکس‌ها و مدارک پشتیبان ارزیابی. دانلود فقط از طریق سامانه و با احراز هویت انجام می‌شود.
          </p>
        </div>

        {canEdit && (
          <form onSubmit={submitAttachment} className="rounded-xl p-3 space-y-3" style={{ background: 'var(--surface-alt)', border: '1px solid var(--border)' }}>
            <div className="grid grid-cols-1 md:grid-cols-12 gap-2">
              <div className="md:col-span-3">
                <label className="block">
                  <span className="mb-1 block text-[11px]" style={{ color: 'var(--text-muted)' }}>نوع پیوست</span>
                  <select
                    className="ui-input"
                    style={INPUT_STYLE}
                    value={attKind}
                    onChange={(event) => setAttKind(event.target.value)}
                  >
                    {Object.entries(ATTACHMENT_KIND_LABELS).map(([value, label]) => (
                      <option key={value} value={value}>{label}</option>
                    ))}
                  </select>
                </label>
              </div>
              <div className="md:col-span-4">
                <label className="block">
                  <span className="mb-1 block text-[11px]" style={{ color: 'var(--text-muted)' }}>توضیح (اختیاری)</span>
                  <input
                    type="text"
                    className="ui-input"
                    style={INPUT_STYLE}
                    value={attDescription}
                    onChange={(event) => setAttDescription(event.target.value)}
                    placeholder="مثلاً نقشه چیدمان ماژول‌ها"
                  />
                </label>
              </div>
              <div className="md:col-span-3">
                <label className="block">
                  <span className="mb-1 block text-[11px]" style={{ color: 'var(--text-muted)' }}>فایل *</span>
                  <input
                    key={attInputKey}
                    type="file"
                    accept=".pdf,.doc,.docx,.xlsx,.xls,.png,.jpg,.jpeg"
                    className="ui-input"
                    style={INPUT_STYLE}
                    onChange={(event) => setAttFile(event.target.files?.[0] || null)}
                    required
                  />
                </label>
              </div>
              <div className="md:col-span-2 flex items-end">
                <button type="submit" disabled={attSaving || !attFile} className="ui-btn ui-btn-primary w-full">
                  <Upload size={15} aria-hidden="true" />
                  {attSaving ? 'در حال بارگذاری...' : 'بارگذاری'}
                </button>
              </div>
            </div>
            <p className="text-[11px]" style={{ color: 'var(--text-muted)' }}>
              فرمت‌های مجاز: PDF، DOC، DOCX، XLSX، XLS، PNG، JPG؛ حداکثر حجم ۱۰ مگابایت.
            </p>
            {attError && (
              <div className="rounded-lg px-3 py-2 text-xs" style={{ background: 'var(--danger-soft)', color: 'var(--danger)' }} role="alert">
                {attError}
              </div>
            )}
          </form>
        )}

        {attachments.length === 0 ? (
          <div className="rounded-lg p-5 text-center text-sm" style={{ background: 'var(--surface-alt)', color: 'var(--text-muted)' }}>
            هنوز پیوستی بارگذاری نشده است.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs min-w-[720px]">
              <thead>
                <tr style={{ color: 'var(--text-muted)', borderBottom: '1px solid var(--border)' }}>
                  <th className="text-right py-2 px-3 font-medium">فایل</th>
                  <th className="text-right py-2 px-3 font-medium">نوع</th>
                  <th className="text-right py-2 px-3 font-medium">توضیحات</th>
                  <th className="text-right py-2 px-3 font-medium">بارگذاری</th>
                  <th className="text-right py-2 px-3 font-medium">عملیات</th>
                </tr>
              </thead>
              <tbody>
                {attachments.map((attachment) => {
                  const downloading = busyKey === `att-download-${attachment.id}`
                  const deleting = busyKey === `att-delete-${attachment.id}`
                  return (
                    <tr key={attachment.id} style={{ borderBottom: '1px solid var(--border)', color: 'var(--text)' }}>
                      <td className="py-2.5 px-3">
                        <div className="font-medium" dir="ltr" style={{ textAlign: 'right' }}>{attachment.file_name || `پیوست ${faNum(attachment.id)}`}</div>
                        <div className="text-[11px] mt-0.5" style={{ color: 'var(--text-muted)' }}>{formatBytes(attachment.file_size)}</div>
                      </td>
                      <td className="py-2.5 px-3">
                        <span className="ui-chip" style={{ background: 'var(--surface-alt)', border: '1px solid var(--border)', color: 'var(--text)' }}>
                          {ATTACHMENT_KIND_LABELS[attachment.kind] || attachment.kind}
                        </span>
                      </td>
                      <td className="py-2.5 px-3" style={{ color: 'var(--text-muted)' }}>{attachment.description || '—'}</td>
                      <td className="py-2.5 px-3" style={{ color: 'var(--text-muted)' }}>
                        {attachment.uploaded_by_name || '—'}
                        <div className="text-[11px] mt-0.5">{formatDateTime(attachment.uploaded_at)}</div>
                      </td>
                      <td className="py-2.5 px-3">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <button
                            type="button"
                            onClick={() => handleDownload(attachment.download_url, attachment.file_name, `att-download-${attachment.id}`)}
                            disabled={downloading}
                            className="ui-btn ui-btn-ghost min-h-8 py-1 px-2.5 text-[11px]"
                          >
                            <Download size={13} aria-hidden="true" />
                            {downloading ? 'در حال دریافت...' : 'دانلود'}
                          </button>
                          {canEdit && (
                            <button
                              type="button"
                              onClick={() => deleteAttachment(attachment)}
                              disabled={deleting}
                              className="ui-btn min-h-8 py-1 px-2.5 text-[11px]"
                              style={{ background: 'var(--danger-soft)', color: 'var(--danger)' }}
                            >
                              <Trash2 size={13} aria-hidden="true" />
                              {deleting ? 'در حال حذف...' : 'حذف'}
                            </button>
                          )}
                        </div>
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {editOpen && (
        <AssessmentForm
          assessment={assessment}
          onClose={() => setEditOpen(false)}
          onSaved={() => {
            setEditOpen(false)
            setActionError('')
            setNotice('ارزیابی مهندسی ویرایش شد.')
            load(true)
          }}
        />
      )}

      {escalateOpen && (
        <Modal
          title="ارجاع ارزیابی به مهندس ارشد"
          subtitle="برای موارد خارج از قواعد استاندارد؛ دلیل ارجاع در سابقه ارزیابی ثبت می‌شود."
          onClose={escalating ? () => {} : () => setEscalateOpen(false)}
          size="sm"
        >
          <form onSubmit={submitEscalation} className="space-y-3">
            {escalateError && (
              <div className="rounded-lg px-3 py-2 text-xs" style={{ background: 'var(--danger-soft)', color: 'var(--danger)' }} role="alert">
                {escalateError}
              </div>
            )}
            <label className="block">
              <span className="mb-1 block text-xs font-medium" style={{ color: 'var(--text-muted)' }}>مهندس ارشد *</span>
              <select
                className="ui-input"
                style={INPUT_STYLE}
                value={escalateTo}
                onChange={(event) => setEscalateTo(event.target.value)}
                required
              >
                <option value="">انتخاب کنید</option>
                {escalationOptions.map((member) => (
                  <option key={`esc-${member.id}`} value={String(member.id)}>
                    {memberLabel(member)}{member.role_code ? ` (${member.role_code})` : ''}
                  </option>
                ))}
              </select>
            </label>
            <label className="block">
              <span className="mb-1 block text-xs font-medium" style={{ color: 'var(--text-muted)' }}>دلیل ارجاع *</span>
              <textarea
                rows={3}
                className="ui-input"
                style={INPUT_STYLE}
                value={escalateReason}
                onChange={(event) => setEscalateReason(event.target.value)}
                placeholder="مثلاً خارج از محدوده قواعد استاندارد ظرفیت"
                required
              />
            </label>
            <div className="flex flex-wrap items-center justify-end gap-2 pt-2" style={{ borderTop: '1px solid var(--border)' }}>
              <button type="button" onClick={() => setEscalateOpen(false)} disabled={escalating} className="ui-btn ui-btn-ghost">
                انصراف
              </button>
              <button type="submit" disabled={escalating} className="ui-btn ui-btn-primary">
                <ShieldAlert size={15} aria-hidden="true" />
                {escalating ? 'در حال ثبت...' : 'ثبت ارجاع'}
              </button>
            </div>
          </form>
        </Modal>
      )}

      {reportOpen && (
        <Modal
          title="ایجاد نسخه جدید گزارش"
          subtitle="فرضیات، ورودی‌ها و چک‌لیست فعلی ارزیابی به‌صورت خودکار در این نسخه تصویر می‌شود."
          onClose={reportSaving ? () => {} : () => setReportOpen(false)}
          size="md"
        >
          <form onSubmit={submitReportForm} className="space-y-3">
            {reportError && (
              <div className="rounded-lg px-3 py-2 text-xs" style={{ background: 'var(--danger-soft)', color: 'var(--danger)' }} role="alert">
                {reportError}
              </div>
            )}
            <label className="block">
              <span className="mb-1 block text-xs font-medium" style={{ color: 'var(--text-muted)' }}>خلاصه گزارش</span>
              <textarea
                rows={4}
                className="ui-input"
                style={INPUT_STYLE}
                value={reportSummary}
                onChange={(event) => setReportSummary(event.target.value)}
                placeholder="خلاصه یافته‌ها، محدودیت‌ها و نتیجه ارزیابی"
              />
            </label>
            <label className="block">
              <span className="mb-1 block text-xs font-medium" style={{ color: 'var(--text-muted)' }}>یادداشت تغییرات (اختیاری)</span>
              <input
                type="text"
                className="ui-input"
                style={INPUT_STYLE}
                value={reportNote}
                onChange={(event) => setReportNote(event.target.value)}
                placeholder="مثلاً اصلاح فرضیات پس از بازدید سایت"
              />
            </label>
            <label className="block">
              <span className="mb-1 block text-xs font-medium" style={{ color: 'var(--text-muted)' }}>فایل گزارش (اختیاری — PDF یا DOCX، حداکثر ۱۰ مگابایت)</span>
              <input
                key={reportInputKey}
                type="file"
                accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                className="ui-input"
                style={INPUT_STYLE}
                onChange={(event) => setReportFile(event.target.files?.[0] || null)}
              />
            </label>
            <p className="text-[11px]" style={{ color: 'var(--text-muted)' }}>
              برای ارسال گزارش به تأیید، ثبت خلاصه یا بارگذاری فایل الزامی است. نسخه ایجادشده در وضعیت «پیش‌نویس» باقی می‌ماند.
            </p>
            <div className="flex flex-wrap items-center justify-end gap-2 pt-2" style={{ borderTop: '1px solid var(--border)' }}>
              <button type="button" onClick={() => setReportOpen(false)} disabled={reportSaving} className="ui-btn ui-btn-ghost">
                انصراف
              </button>
              <button type="submit" disabled={reportSaving} className="ui-btn ui-btn-primary">
                <Plus size={15} aria-hidden="true" />
                {reportSaving ? 'در حال ایجاد...' : 'ایجاد پیش‌نویس گزارش'}
              </button>
            </div>
          </form>
        </Modal>
      )}

      {decision && (
        <Modal
          title={decision.type === 'approve' ? 'تأیید گزارش مهندسی' : 'رد گزارش مهندسی'}
          subtitle={`نسخه ${faNum(decision.report.version)} — ${REPORT_STATUS_LABELS[decision.report.status] || decision.report.status}`}
          onClose={deciding ? () => {} : () => setDecision(null)}
          size="sm"
        >
          <form onSubmit={submitDecision} className="space-y-3">
            {decisionError && (
              <div className="rounded-lg px-3 py-2 text-xs" style={{ background: 'var(--danger-soft)', color: 'var(--danger)' }} role="alert">
                {decisionError}
              </div>
            )}
            <div className="rounded-lg px-3 py-2 text-xs" style={{ background: 'var(--surface-alt)', color: 'var(--text)' }}>
              {decision.type === 'approve'
                ? 'با تأیید این نسخه، امکان انتشار آن برای نقش‌های مجاز فراهم می‌شود. انتشار به‌صورت خودکار انجام نمی‌شود.'
                : 'نسخه ردشده قابل انتشار نیست؛ برای ادامه باید نسخه جدیدی ایجاد و ارسال شود.'}
            </div>
            <label className="block">
              <span className="mb-1 block text-xs font-medium" style={{ color: 'var(--text-muted)' }}>
                {decision.type === 'reject' ? 'دلیل رد گزارش *' : 'نظر تأییدکننده (اختیاری)'}
              </span>
              <textarea
                rows={3}
                className="ui-input"
                style={INPUT_STYLE}
                value={decisionNote}
                onChange={(event) => setDecisionNote(event.target.value)}
                placeholder={decision.type === 'reject' ? 'موارد نیازمند اصلاح را بنویسید' : 'یادداشت اختیاری'}
                required={decision.type === 'reject'}
              />
            </label>
            <div className="flex flex-wrap items-center justify-end gap-2 pt-2" style={{ borderTop: '1px solid var(--border)' }}>
              <button type="button" onClick={() => setDecision(null)} disabled={deciding} className="ui-btn ui-btn-ghost">
                انصراف
              </button>
              <button
                type="submit"
                disabled={deciding}
                className="ui-btn"
                style={decision.type === 'approve'
                  ? { background: 'var(--success-soft)', color: 'var(--success)' }
                  : { background: 'var(--danger-soft)', color: 'var(--danger)' }}
              >
                {decision.type === 'approve'
                  ? <CheckCircle2 size={15} aria-hidden="true" />
                  : <XCircle size={15} aria-hidden="true" />}
                {deciding
                  ? 'در حال ثبت...'
                  : decision.type === 'approve' ? 'ثبت تأیید' : 'ثبت رد گزارش'}
              </button>
            </div>
          </form>
        </Modal>
      )}

      {printReport && (
        <ReportPrintView assessment={assessment} report={printReport} onClose={() => setPrintReport(null)} />
      )}
    </div>
  )
}
