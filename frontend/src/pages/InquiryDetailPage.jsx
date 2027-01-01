import { useCallback, useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import {
  AlertCircle,
  ArrowRight,
  Briefcase,
  CheckCircle2,
  Clock,
  FileText,
  Plus,
  RefreshCw,
  Send,
  UserCheck,
  Wrench,
  XCircle,
} from 'lucide-react'
import api from '../api/client'
import { fetchAll } from '../lib/fetchAll'
import { useAuth } from '../context/AuthContext'
import { faNum, formatDateTime, formatJalali } from '../lib/format'
import {
  REPORT_STATUS_LABELS,
  REPORT_STATUS_STYLES,
  canWriteEngineering,
} from '../lib/engineering'
import {
  PROPOSAL_STATUS_LABELS,
  PROPOSAL_STATUS_STYLES,
  canReadCommercial,
  canWriteCommercial,
  proposalTitle,
} from '../lib/commercial'
import {
  CONTRACT_LABELS,
  FINANCING_LABELS,
  GATE_SEVERITY_LABELS,
  INQUIRY_STATUS_LABELS,
  INQUIRY_STATUS_STYLES,
  INSTALLATION_LABELS,
  INTAKE_LABELS,
  QUALIFICATION_LABELS,
  QUALIFICATION_STYLES,
  SLA_LABELS,
  SLA_STYLES,
  SOURCE_LABELS,
  TIER_LABELS,
  TIER_STYLES,
  TRACK_LABELS,
  TRACK_STYLES,
  COMPLEXITY_STYLES,
  formatKw,
  formatScore,
  labelOf,
} from '../lib/inquiryLabels'

const CARD_STYLE = { background: 'var(--surface)', border: '1px solid var(--border)' }
const INPUT_STYLE = { background: 'var(--surface-alt)', color: 'var(--text)', border: '1px solid var(--border)' }

const PRIORITY_COMPONENT_LABELS = {
  scale: 'ظرفیت',
  financing: 'تأمین مالی',
  contract: 'نوع قرارداد',
  company: 'شرکت',
  readiness: 'آمادگی ورودی',
  installation: 'نوع نصب',
  source: 'منبع',
}

const COMPLEXITY_COMPONENT_LABELS = {
  scale: 'ظرفیت',
  site_count: 'تعداد سایت',
  dispersion: 'پراکندگی استانی',
  installation_mix: 'ترکیب نصب',
  financing: 'تأمین مالی',
  contract: 'نوع قرارداد',
}

function errorText(err, fallback) {
  const data = err?.response?.data
  if (!data) return fallback
  if (typeof data === 'string') return data
  if (data.detail) return String(data.detail)
  for (const value of Object.values(data)) {
    if (Array.isArray(value) && value.length) return String(value[0])
    if (typeof value === 'string') return value
  }
  return fallback
}

function memberLabel(member) {
  return member.full_name || member.name || member.email || `کاربر ${faNum(member.id)}`
}

function Badge({ value, map, styles }) {
  if (!value) return <span style={{ color: 'var(--text-muted)' }}>—</span>
  return (
    <span className={`inline-block px-2 py-0.5 rounded-full text-xs font-medium whitespace-nowrap ${styles?.[value] || ''}`}>
      {labelOf(map, value)}
    </span>
  )
}

function InfoItem({ label, children }) {
  return (
    <div>
      <div className="text-xs" style={{ color: 'var(--text-muted)' }}>{label}</div>
      <div className="text-sm mt-0.5 font-medium" style={{ color: 'var(--text)' }}>{children}</div>
    </div>
  )
}

function BreakdownTable({ components, labels }) {
  const entries = Object.entries(components || {})
  if (!entries.length) return null
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-xs">
        <thead>
          <tr style={{ color: 'var(--text-muted)', borderBottom: '1px solid var(--border)' }}>
            <th className="text-right py-1.5 px-2">جزء</th>
            <th className="text-right py-1.5 px-2">مقدار</th>
            <th className="text-right py-1.5 px-2">وزن</th>
            <th className="text-right py-1.5 px-2">سهم</th>
          </tr>
        </thead>
        <tbody>
          {entries.map(([key, item]) => (
            <tr key={key} style={{ borderBottom: '1px solid var(--border)' }}>
              <td className="py-1.5 px-2" style={{ color: 'var(--text)' }}>{labels[key] || key}</td>
              <td className="py-1.5 px-2" dir="ltr" style={{ color: 'var(--text-muted)' }}>{formatScore(item.raw)}</td>
              <td className="py-1.5 px-2" dir="ltr" style={{ color: 'var(--text-muted)' }}>{formatScore(item.weight)}</td>
              <td className="py-1.5 px-2 font-semibold" dir="ltr" style={{ color: 'var(--text)' }}>{formatScore(item.contribution)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function GatesList({ gates }) {
  if (!gates?.length) return null
  return (
    <ul className="space-y-2">
      {gates.map((gate) => (
        <li key={gate.code} className="flex items-start gap-2 text-xs">
          {gate.passed ? (
            <CheckCircle2 size={15} className="mt-0.5 shrink-0 text-emerald-600 dark:text-emerald-400" aria-hidden="true" />
          ) : gate.severity === 'hard' ? (
            <XCircle size={15} className="mt-0.5 shrink-0 text-red-600 dark:text-red-400" aria-hidden="true" />
          ) : (
            <AlertCircle size={15} className="mt-0.5 shrink-0 text-amber-600 dark:text-amber-400" aria-hidden="true" />
          )}
          <div className="flex-1">
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-semibold" style={{ color: 'var(--text)' }}>{gate.label || gate.code}</span>
              <span
                className={`px-1.5 py-0.5 rounded text-[10px] ${
                  gate.severity === 'hard'
                    ? 'bg-slate-100 text-slate-700 dark:bg-slate-700 dark:text-slate-200'
                    : 'bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-200'
                }`}
              >
                {labelOf(GATE_SEVERITY_LABELS, gate.severity)}
              </span>
            </div>
            <p className="mt-0.5" style={{ color: 'var(--text-muted)' }}>{gate.message}</p>
          </div>
        </li>
      ))}
    </ul>
  )
}

export default function InquiryDetailPage() {
  const { id } = useParams()
  const { user } = useAuth()

  const [inquiry, setInquiry] = useState(null)
  const [members, setMembers] = useState([])
  const [engineering, setEngineering] = useState(null)
  const [proposals, setProposals] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  const [assessNotes, setAssessNotes] = useState('')
  const [trackOverride, setTrackOverride] = useState('')
  const [assignTo, setAssignTo] = useState('')
  const [assessing, setAssessing] = useState(false)

  const [infoNote, setInfoNote] = useState('')
  const [infoFields, setInfoFields] = useState('')
  const [requesting, setRequesting] = useState(false)

  const [patchStatus, setPatchStatus] = useState('')
  const [patchAssignedTo, setPatchAssignedTo] = useState('')
  const [patchNotes, setPatchNotes] = useState('')
  const [patching, setPatching] = useState(false)

  const [convertOwner, setConvertOwner] = useState('')
  const [converting, setConverting] = useState(false)

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const { data } = await api.get(`/crm/inquiries/${id}/`)
      setInquiry(data)
      setPatchAssignedTo(data.assigned_to ? String(data.assigned_to) : '')
      setPatchNotes(data.admin_notes || '')
    } catch (err) {
      setError(errorText(err, 'خطا در دریافت اطلاعات درخواست'))
      setInquiry(null)
    } finally {
      setLoading(false)
    }
  }, [id])

  useEffect(() => {
    load()
  }, [load])

  useEffect(() => {
    let alive = true
    api.get('/team/members/')
      .then(({ data }) => {
        if (!alive) return
        setMembers(Array.isArray(data) ? data : data.results || [])
      })
      .catch(() => {})
    return () => { alive = false }
  }, [])

  useEffect(() => {
    let alive = true
    fetchAll('/engineering/assessments/', { inquiry: id })
      .then((rows) => {
        if (alive) setEngineering(rows)
      })
      .catch(() => {
        if (alive) setEngineering(null)
      })
    return () => { alive = false }
  }, [id])

  const canCreateEngineering = canWriteEngineering(user)
  const canReadCom = canReadCommercial(user)
  const canWriteCom = canWriteCommercial(user)

  useEffect(() => {
    if (!canReadCom) return undefined
    let alive = true
    fetchAll('/commercial/proposals/', { inquiry: id })
      .then((rows) => {
        if (alive) setProposals(rows)
      })
      .catch(() => {
        if (alive) setProposals(null)
      })
    return () => { alive = false }
  }, [id, canReadCom])

  async function runAssess(event) {
    event.preventDefault()
    setAssessing(true)
    setNotice('')
    setError('')
    try {
      const payload = { notes: assessNotes }
      if (trackOverride) payload.track_override = trackOverride
      if (assignTo === 'none') payload.assign_to = null
      else if (assignTo) payload.assign_to = Number(assignTo)
      const { data } = await api.post(`/crm/inquiries/${id}/assess/`, payload)
      const result = data.assessment
      setNotice(
        `ارزیابی ثبت شد: ${labelOf(QUALIFICATION_LABELS, result.eligibility_status)}` +
        (result.track ? ` — ${labelOf(TRACK_LABELS, result.track)}` : '')
      )
      setAssessNotes('')
      setTrackOverride('')
      setAssignTo('')
      await load()
    } catch (err) {
      setError(errorText(err, 'خطا در ثبت ارزیابی'))
    } finally {
      setAssessing(false)
    }
  }

  async function requestInfo(event) {
    event.preventDefault()
    setRequesting(true)
    setNotice('')
    setError('')
    try {
      const fields = infoFields.split(',').map((item) => item.trim()).filter(Boolean)
      await api.post(`/crm/inquiries/${id}/request-info/`, { note: infoNote, fields })
      setNotice('درخواست اطلاعات ثبت شد و وضعیت به «در انتظار اطلاعات» تغییر یافت.')
      setInfoNote('')
      setInfoFields('')
      await load()
    } catch (err) {
      setError(errorText(err, 'خطا در ثبت درخواست اطلاعات'))
    } finally {
      setRequesting(false)
    }
  }

  async function patchInquiry(event) {
    event.preventDefault()
    setPatching(true)
    setNotice('')
    setError('')
    try {
      const payload = {
        assigned_to: patchAssignedTo ? Number(patchAssignedTo) : null,
        admin_notes: patchNotes,
      }
      if (patchStatus) payload.status = patchStatus
      await api.patch(`/crm/inquiries/${id}/`, payload)
      setNotice('تغییرات درخواست ذخیره شد.')
      setPatchStatus('')
      await load()
    } catch (err) {
      setError(errorText(err, 'خطا در ذخیره تغییرات'))
    } finally {
      setPatching(false)
    }
  }

  async function convertInquiry() {
    if (!window.confirm('این درخواست به سرنخ تبدیل شود؟')) return
    setConverting(true)
    setNotice('')
    setError('')
    try {
      const payload = convertOwner ? { owner: Number(convertOwner) } : {}
      const { data } = await api.post(`/crm/inquiries/${id}/convert/`, payload)
      setNotice(
        data.created
          ? `سرنخ ${data.lead.code} با موفقیت ایجاد شد.`
          : 'این درخواست قبلاً به سرنخ تبدیل شده است.'
      )
      await load()
    } catch (err) {
      setError(errorText(err, 'خطا در تبدیل به سرنخ'))
    } finally {
      setConverting(false)
    }
  }

  if (loading && !inquiry) {
    return <div dir="rtl" className="p-8 text-center text-sm" style={{ color: 'var(--text-muted)' }}>در حال بارگذاری...</div>
  }

  if (!inquiry) {
    return (
      <div dir="rtl" className="space-y-4">
        <div className="rounded-xl px-4 py-3 text-sm" style={{ background: 'var(--danger-soft)', color: 'var(--danger)' }} role="alert">
          {error || 'درخواست یافت نشد'}
        </div>
        <Link to="/inquiries" className="text-sm hover:underline" style={{ color: 'var(--brand)' }}>
          بازگشت به درخواست‌ها
        </Link>
      </div>
    )
  }

  const latest = inquiry.latest_assessment
  const history = inquiry.assessments || []
  const closedForAssess = ['converted', 'rejected', 'spam'].includes(inquiry.status) || Boolean(inquiry.converted_lead)
  const canConvert = !closedForAssess
  const priorityBreakdown = latest?.priority_breakdown || {}
  const complexityBreakdown = latest?.complexity_breakdown || {}
  const perSite = complexityBreakdown.per_site || []

  return (
    <div dir="rtl" className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3 min-w-0">
          <Link
            to="/inquiries"
            className="w-9 h-9 rounded-lg flex items-center justify-center shrink-0"
            style={{ background: 'var(--surface)', border: '1px solid var(--border)', color: 'var(--text-muted)' }}
            aria-label="بازگشت به درخواست‌ها"
          >
            <ArrowRight size={17} aria-hidden="true" />
          </Link>
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="text-xl font-bold truncate" style={{ color: 'var(--text)' }}>{inquiry.title}</h1>
              <Badge value={inquiry.status} map={INQUIRY_STATUS_LABELS} styles={INQUIRY_STATUS_STYLES} />
            </div>
            <div className="text-xs mt-1 flex flex-wrap gap-3" style={{ color: 'var(--text-muted)' }}>
              <span dir="ltr" className="font-mono">{inquiry.reference}</span>
              <span>{inquiry.full_name}{inquiry.company ? ` — ${inquiry.company}` : ''}</span>
              <span>ایجاد: {formatJalali(inquiry.created_at)}</span>
            </div>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <button type="button" onClick={load} className="ui-btn ui-btn-ghost">
            <RefreshCw size={15} aria-hidden="true" />
            بروزرسانی
          </button>
        </div>
      </div>

      {notice && (
        <div className="rounded-xl px-4 py-3 text-sm" style={{ background: 'var(--success-soft)', color: 'var(--success)' }} role="status">
          {notice}
        </div>
      )}
      {error && (
        <div className="rounded-xl px-4 py-3 text-sm" style={{ background: 'var(--danger-soft)', color: 'var(--danger)' }} role="alert">
          {error}
        </div>
      )}

      {/* Intake summary */}
      <section className="rounded-xl shadow-sm p-5" style={CARD_STYLE}>
        <h2 className="text-base font-bold mb-4" style={{ color: 'var(--text)' }}>مشخصات درخواست</h2>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <InfoItem label="ظرفیت کل">{formatKw(inquiry.total_capacity_kw)}</InfoItem>
          <InfoItem label="تعداد واحد / سایت">{faNum(inquiry.unit_count)} واحد / {faNum(inquiry.site_count)} سایت</InfoItem>
          <InfoItem label="حالت ورودی">{labelOf(INTAKE_LABELS, inquiry.intake_mode)}</InfoItem>
          <InfoItem label="استان / شهر">{inquiry.province || '—'}{inquiry.city ? ` / ${inquiry.city}` : ''}</InfoItem>
          <InfoItem label="نوع نصب">{labelOf(INSTALLATION_LABELS, inquiry.installation_type)}</InfoItem>
          <InfoItem label="نوع قرارداد">{labelOf(CONTRACT_LABELS, inquiry.contract_type)}</InfoItem>
          <InfoItem label="تأمین مالی">{labelOf(FINANCING_LABELS, inquiry.financing_type)}</InfoItem>
          <InfoItem label="منبع">{labelOf(SOURCE_LABELS, inquiry.source)}</InfoItem>
          <InfoItem label="ایمیل"><span dir="ltr">{inquiry.email}</span></InfoItem>
          <InfoItem label="تلفن"><span dir="ltr">{inquiry.phone}</span></InfoItem>
          <InfoItem label="رضایت‌نامه">{inquiry.consent_given ? `ثبت‌شده (${inquiry.consent_version || '—'})` : 'ثبت نشده'}</InfoItem>
          <InfoItem label="SLA">
            <span className={`inline-block px-2 py-0.5 rounded-full text-xs font-medium ${SLA_STYLES[inquiry.sla_state] || ''}`}>
              {labelOf(SLA_LABELS, inquiry.sla_state)}
            </span>
          </InfoItem>
        </div>
        {inquiry.description && (
          <div className="mt-4">
            <div className="text-xs mb-1" style={{ color: 'var(--text-muted)' }}>توضیحات متقاضی</div>
            <p className="text-sm whitespace-pre-wrap leading-6" style={{ color: 'var(--text)' }}>{inquiry.description}</p>
          </div>
        )}
        {inquiry.admin_notes && (
          <div className="mt-4">
            <div className="text-xs mb-1" style={{ color: 'var(--text-muted)' }}>یادداشت داخلی</div>
            <p className="text-sm whitespace-pre-wrap leading-6" style={{ color: 'var(--text)' }}>{inquiry.admin_notes}</p>
          </div>
        )}
        {inquiry.info_request_note && (
          <div className="mt-4 rounded-lg p-3" style={{ background: 'var(--surface-alt)', border: '1px solid var(--border)' }}>
            <div className="text-xs font-semibold mb-1" style={{ color: 'var(--text-muted)' }}>
              آخرین درخواست اطلاعات {inquiry.awaiting_info_at ? `— ${formatDateTime(inquiry.awaiting_info_at)}` : ''}
            </div>
            <p className="text-sm whitespace-pre-wrap" style={{ color: 'var(--text)' }}>{inquiry.info_request_note}</p>
            {inquiry.info_requested_fields?.length > 0 && (
              <div className="flex flex-wrap gap-1.5 mt-2">
                {inquiry.info_requested_fields.map((item) => (
                  <span key={item} className="text-xs px-2 py-0.5 rounded-full" style={{ background: 'var(--surface)', border: '1px solid var(--border)', color: 'var(--text-muted)' }}>
                    {item}
                  </span>
                ))}
              </div>
            )}
          </div>
        )}
        {inquiry.province_distribution && Object.keys(inquiry.province_distribution).length > 0 && (
          <div className="mt-4">
            <div className="text-xs mb-1.5" style={{ color: 'var(--text-muted)' }}>پراکندگی استانی</div>
            <div className="flex flex-wrap gap-1.5">
              {Object.entries(inquiry.province_distribution).map(([province, units]) => (
                <span key={province} className="text-xs px-2 py-1 rounded-lg" style={{ background: 'var(--surface-alt)', border: '1px solid var(--border)', color: 'var(--text)' }}>
                  {province}: {faNum(units)} واحد
                </span>
              ))}
            </div>
          </div>
        )}
        {inquiry.sites?.length > 0 && (
          <div className="mt-4 overflow-x-auto">
            <div className="text-xs mb-1.5" style={{ color: 'var(--text-muted)' }}>سایت‌ها</div>
            <table className="w-full text-xs">
              <thead>
                <tr style={{ color: 'var(--text-muted)', borderBottom: '1px solid var(--border)' }}>
                  <th className="text-right py-2 px-2">نام</th>
                  <th className="text-right py-2 px-2">استان / شهر</th>
                  <th className="text-right py-2 px-2">واحد</th>
                  <th className="text-right py-2 px-2">ظرفیت هر واحد</th>
                  <th className="text-right py-2 px-2">ظرفیت کل</th>
                  <th className="text-right py-2 px-2">نوع نصب</th>
                </tr>
              </thead>
              <tbody>
                {inquiry.sites.map((site) => (
                  <tr key={site.id} style={{ borderBottom: '1px solid var(--border)', color: 'var(--text)' }}>
                    <td className="py-2 px-2">{site.name || `سایت ${faNum(site.id)}`}</td>
                    <td className="py-2 px-2">{site.province} / {site.city}</td>
                    <td className="py-2 px-2">{faNum(site.unit_count)}</td>
                    <td className="py-2 px-2">{formatKw(site.capacity_per_unit_kw)}</td>
                    <td className="py-2 px-2">{formatKw(site.total_capacity_kw)}</td>
                    <td className="py-2 px-2">{labelOf(INSTALLATION_LABELS, site.installation_type)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {/* DEV-07a: linked engineering assessments (read-only summary) */}
      {engineering !== null && (
        <section className="rounded-xl shadow-sm p-5 space-y-3" style={CARD_STYLE}>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-base font-bold flex items-center gap-2" style={{ color: 'var(--text)' }}>
              <Wrench size={17} aria-hidden="true" />
              ارزیابی‌های مهندسی ({faNum(engineering.length)})
            </h2>
            {canCreateEngineering && (
              <Link
                to={`/engineering?new=1&inquiry=${inquiry.id}`}
                className="ui-btn ui-btn-ghost min-h-9 py-1 px-3 text-xs"
              >
                <Plus size={14} aria-hidden="true" />
                ایجاد ارزیابی مهندسی
              </Link>
            )}
          </div>
          {engineering.length === 0 ? (
            <p className="text-xs rounded-lg p-4 text-center" style={{ background: 'var(--surface-alt)', color: 'var(--text-muted)' }}>
              هنوز ارزیابی مهندسی برای این درخواست ثبت نشده است.
            </p>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
              {engineering.map((item) => (
                <Link
                  key={item.id}
                  to={`/engineering/${item.id}`}
                  className="rounded-lg p-3 block transition-colors hover:bg-[var(--surface-2)]"
                  style={{ background: 'var(--surface-alt)', border: '1px solid var(--border)', textDecoration: 'none' }}
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="text-sm font-bold" style={{ color: 'var(--text)' }}>{item.title}</span>
                    {item.latest_report_status ? (
                      <span className={`ui-chip ${REPORT_STATUS_STYLES[item.latest_report_status] || ''}`}>
                        {REPORT_STATUS_LABELS[item.latest_report_status] || item.latest_report_status}
                      </span>
                    ) : (
                      <span className="text-[11px]" style={{ color: 'var(--text-muted)' }}>بدون گزارش</span>
                    )}
                  </div>
                  <div className="text-[11px] mt-1.5 flex flex-wrap gap-x-3 gap-y-1" style={{ color: 'var(--text-muted)' }}>
                    <span>مهندس مسئول: {item.responsible_engineer_name || '—'}</span>
                    {item.latest_report_version && <span>آخرین نسخه: {faNum(item.latest_report_version)}</span>}
                    <span>به‌روزرسانی: {formatDateTime(item.updated_at)}</span>
                  </div>
                </Link>
              ))}
            </div>
          )}
        </section>
      )}

      {/* DEV-07b: linked commercial proposals (read-only summary) */}
      {proposals !== null && (
        <section className="rounded-xl shadow-sm p-5 space-y-3" style={CARD_STYLE}>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-base font-bold flex items-center gap-2" style={{ color: 'var(--text)' }}>
              <Briefcase size={17} aria-hidden="true" />
              پیشنهادهای تجاری ({faNum(proposals.length)})
            </h2>
            {canWriteCom && (
              <Link
                to={`/commercial?new=1&inquiry=${inquiry.id}`}
                className="ui-btn ui-btn-ghost min-h-9 py-1 px-3 text-xs"
              >
                <Plus size={14} aria-hidden="true" />
                ایجاد پیشنهاد تجاری
              </Link>
            )}
          </div>
          {proposals.length === 0 ? (
            <p className="text-xs rounded-lg p-4 text-center" style={{ background: 'var(--surface-alt)', color: 'var(--text-muted)' }}>
              هنوز پیشنهاد تجاری برای این درخواست ثبت نشده است.
            </p>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
              {proposals.map((item) => (
                <Link
                  key={item.id}
                  to={`/commercial/proposals/${item.id}`}
                  className="rounded-lg p-3 block transition-colors hover:bg-[var(--surface-2)]"
                  style={{ background: 'var(--surface-alt)', border: '1px solid var(--border)', textDecoration: 'none' }}
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="text-sm font-bold" style={{ color: 'var(--text)' }}>{proposalTitle(item)}</span>
                    <span className={`ui-chip ${PROPOSAL_STATUS_STYLES[item.status] || ''}`}>
                      {PROPOSAL_STATUS_LABELS[item.status] || item.status}
                    </span>
                  </div>
                  <div className="text-[11px] mt-1.5 flex flex-wrap gap-x-3 gap-y-1" style={{ color: 'var(--text-muted)' }}>
                    <span>نسخه‌ها: {faNum(item.versions_count || 0)}</span>
                    <span>ایجاد: {formatDateTime(item.created_at)}</span>
                  </div>
                </Link>
              ))}
            </div>
          )}
        </section>
      )}

      {/* Qualification result */}
      <section className="rounded-xl shadow-sm p-5 space-y-4" style={CARD_STYLE}>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-base font-bold" style={{ color: 'var(--text)' }}>نتیجه ارزیابی صلاحیت</h2>
          <div className="flex flex-wrap items-center gap-2 text-xs" style={{ color: 'var(--text-muted)' }}>
            {inquiry.ruleset_version && <span>نسخه قواعد: {faNum(inquiry.ruleset_version)}</span>}
            {inquiry.assessed_at && <span>زمان ارزیابی: {formatDateTime(inquiry.assessed_at)}</span>}
            {inquiry.assessed_by_name && <span>ارزیاب: {inquiry.assessed_by_name}</span>}
          </div>
        </div>

        <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
          <div className="rounded-lg p-3" style={{ background: 'var(--surface-alt)', border: '1px solid var(--border)' }}>
            <div className="text-xs mb-1.5" style={{ color: 'var(--text-muted)' }}>صلاحیت</div>
            <Badge value={inquiry.qualification_status} map={QUALIFICATION_LABELS} styles={QUALIFICATION_STYLES} />
          </div>
          <div className="rounded-lg p-3" style={{ background: 'var(--surface-alt)', border: '1px solid var(--border)' }}>
            <div className="text-xs mb-1.5" style={{ color: 'var(--text-muted)' }}>اولویت</div>
            <div className="flex items-center gap-2">
              <span className="text-lg font-extrabold" dir="ltr" style={{ color: 'var(--text)' }}>{formatScore(inquiry.priority_score)}</span>
              <Badge value={inquiry.priority_tier} map={TIER_LABELS} styles={TIER_STYLES} />
            </div>
          </div>
          <div className="rounded-lg p-3" style={{ background: 'var(--surface-alt)', border: '1px solid var(--border)' }}>
            <div className="text-xs mb-1.5" style={{ color: 'var(--text-muted)' }}>پیچیدگی</div>
            <div className="flex items-center gap-2">
              <span className="text-lg font-extrabold" dir="ltr" style={{ color: 'var(--text)' }}>{formatScore(inquiry.complexity_score)}</span>
              <Badge value={inquiry.complexity_tier} map={TIER_LABELS} styles={COMPLEXITY_STYLES} />
            </div>
          </div>
          <div className="rounded-lg p-3" style={{ background: 'var(--surface-alt)', border: '1px solid var(--border)' }}>
            <div className="text-xs mb-1.5" style={{ color: 'var(--text-muted)' }}>مسیر پیشنهادی</div>
            <div className="flex flex-wrap items-center gap-2">
              <Badge value={inquiry.track} map={TRACK_LABELS} styles={TRACK_STYLES} />
              {latest?.is_manual_override && (
                <span className="text-[10px] px-1.5 py-0.5 rounded bg-indigo-100 text-indigo-800 dark:bg-indigo-900/40 dark:text-indigo-200">
                  بازنویسی دستی
                </span>
              )}
              {latest?.requires_human_review && (
                <span className="text-[10px] px-1.5 py-0.5 rounded bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-200">
                  نیازمند بررسی انسانی
                </span>
              )}
            </div>
          </div>
        </div>

        {!latest ? (
          <div className="rounded-lg p-6 text-center text-sm" style={{ background: 'var(--surface-alt)', color: 'var(--text-muted)' }}>
            هنوز ارزیابی‌ای برای این درخواست ثبت نشده است. از فرم «ارزیابی / بازارزیابی» در پایین صفحه استفاده کنید.
          </div>
        ) : (
          <div className="space-y-4">
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
              <div className="rounded-lg p-4" style={{ background: 'var(--surface-alt)', border: '1px solid var(--border)' }}>
                <h3 className="text-sm font-bold mb-3" style={{ color: 'var(--text)' }}>گیت‌های صلاحیت</h3>
                <GatesList gates={latest.gates} />
                {latest.missing_fields?.length > 0 && (
                  <div className="mt-3 text-xs" style={{ color: 'var(--text-muted)' }}>
                    فیلدهای ناقص: {latest.missing_fields.join('، ')}
                  </div>
                )}
              </div>
              <div className="rounded-lg p-4" style={{ background: 'var(--surface-alt)', border: '1px solid var(--border)' }}>
                <h3 className="text-sm font-bold mb-3" style={{ color: 'var(--text)' }}>جزئیات اولویت</h3>
                <BreakdownTable components={priorityBreakdown.components} labels={PRIORITY_COMPONENT_LABELS} />
                <div className="mt-2 text-xs flex justify-between" style={{ color: 'var(--text-muted)' }}>
                  <span>مجموع وزن‌ها: {formatScore(priorityBreakdown.total_weight)}</span>
                  <span>امتیاز نهایی: <b style={{ color: 'var(--text)' }}>{formatScore(latest.priority_score)}</b></span>
                </div>
              </div>
            </div>

            <div className="rounded-lg p-4" style={{ background: 'var(--surface-alt)', border: '1px solid var(--border)' }}>
              <h3 className="text-sm font-bold mb-3" style={{ color: 'var(--text)' }}>جزئیات پیچیدگی</h3>
              {complexityBreakdown.inputs && (
                <div className="flex flex-wrap gap-3 mb-3 text-xs" style={{ color: 'var(--text-muted)' }}>
                  <span>تعداد سایت: {faNum(complexityBreakdown.inputs.site_count)}</span>
                  <span>تعداد استان: {faNum(complexityBreakdown.inputs.province_count)}</span>
                  <span>ترکیب نصب: {complexityBreakdown.inputs.installation_mix || '—'}</span>
                  <span>ظرفیت کل: {formatKw(complexityBreakdown.inputs.total_capacity_kw)}</span>
                </div>
              )}
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                <BreakdownTable components={complexityBreakdown.components} labels={COMPLEXITY_COMPONENT_LABELS} />
                <div>
                  <div className="text-xs mb-2" style={{ color: 'var(--text-muted)' }}>
                    امتیاز نهایی پیچیدگی: <b style={{ color: 'var(--text)' }}>{formatScore(latest.complexity_score)}</b>
                  </div>
                  {perSite.length > 0 && (
                    <div className="overflow-x-auto">
                      <table className="w-full text-xs">
                        <thead>
                          <tr style={{ color: 'var(--text-muted)', borderBottom: '1px solid var(--border)' }}>
                            <th className="text-right py-1.5 px-2">سایت</th>
                            <th className="text-right py-1.5 px-2">استان</th>
                            <th className="text-right py-1.5 px-2">ظرفیت</th>
                            <th className="text-right py-1.5 px-2">نوع نصب</th>
                            <th className="text-right py-1.5 px-2">امتیاز ظرفیت</th>
                            <th className="text-right py-1.5 px-2">امتیاز نصب</th>
                          </tr>
                        </thead>
                        <tbody>
                          {perSite.map((site) => (
                            <tr key={site.site_id} style={{ borderBottom: '1px solid var(--border)', color: 'var(--text)' }}>
                              <td className="py-1.5 px-2">{site.label}</td>
                              <td className="py-1.5 px-2">{site.province}</td>
                              <td className="py-1.5 px-2">{formatKw(site.capacity_kw)}</td>
                              <td className="py-1.5 px-2">{labelOf(INSTALLATION_LABELS, site.installation_type)}</td>
                              <td className="py-1.5 px-2" dir="ltr">{formatScore(site.scale_score)}</td>
                              <td className="py-1.5 px-2" dir="ltr">{formatScore(site.installation_score)}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                </div>
              </div>
            </div>

            {latest.notes && (
              <div className="text-sm" style={{ color: 'var(--text)' }}>
                <span className="text-xs" style={{ color: 'var(--text-muted)' }}>یادداشت ارزیاب: </span>
                {latest.notes}
              </div>
            )}
          </div>
        )}
      </section>

      {/* History */}
      {history.length > 0 && (
        <section className="rounded-xl shadow-sm p-5" style={CARD_STYLE}>
          <h2 className="text-base font-bold mb-3" style={{ color: 'var(--text)' }}>
            تاریخچه ارزیابی‌ها ({faNum(history.length)})
          </h2>
          <div className="space-y-2">
            {history.map((row) => (
              <div key={row.id} className="rounded-lg p-3 text-xs" style={{ background: 'var(--surface-alt)', border: '1px solid var(--border)' }}>
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-mono" style={{ color: 'var(--text-muted)' }}>#{faNum(row.id)}</span>
                  <Badge value={row.eligibility_status} map={QUALIFICATION_LABELS} styles={QUALIFICATION_STYLES} />
                  <span style={{ color: 'var(--text-muted)' }}>نسخه قواعد {faNum(row.ruleset_version)}</span>
                  <Badge value={row.track} map={TRACK_LABELS} styles={TRACK_STYLES} />
                  {row.is_manual_override && (
                    <span className="px-1.5 py-0.5 rounded bg-indigo-100 text-indigo-800 dark:bg-indigo-900/40 dark:text-indigo-200">بازنویسی دستی</span>
                  )}
                  <span className="mr-auto" style={{ color: 'var(--text-muted)' }}>{formatDateTime(row.created_at)}</span>
                </div>
                <div className="mt-1.5 flex flex-wrap gap-3" style={{ color: 'var(--text-muted)' }}>
                  <span>اولویت: <b style={{ color: 'var(--text)' }}>{formatScore(row.priority_score)}</b> ({labelOf(TIER_LABELS, row.priority_tier)})</span>
                  <span>پیچیدگی: <b style={{ color: 'var(--text)' }}>{formatScore(row.complexity_score)}</b> ({labelOf(TIER_LABELS, row.complexity_tier)})</span>
                  {row.assessed_by_name && <span>ارزیاب: {row.assessed_by_name}</span>}
                  {row.notes && <span>یادداشت: {row.notes}</span>}
                </div>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Actions */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
        {/* Assess */}
        <section className="rounded-xl shadow-sm p-5" style={CARD_STYLE}>
          <h2 className="text-base font-bold mb-1 flex items-center gap-2" style={{ color: 'var(--text)' }}>
            <FileText size={17} aria-hidden="true" />
            ارزیابی / بازارزیابی
          </h2>
          <p className="text-xs mb-3" style={{ color: 'var(--text-muted)' }}>
            ارزیابی با آخرین نسخه فعال قواعد اجرا و در تاریخچه ثبت می‌شود.
          </p>
          {closedForAssess ? (
            <div className="rounded-lg px-3 py-2 text-xs" style={{ background: 'var(--surface-alt)', color: 'var(--text-muted)' }}>
              درخواست‌های تبدیل‌شده، ردشده یا اسپم قابل ارزیابی نیستند.
            </div>
          ) : (
            <form onSubmit={runAssess} className="space-y-3">
              <div>
                <label className="block text-xs mb-1" style={{ color: 'var(--text-muted)' }}>یادداشت ارزیاب (اختیاری)</label>
                <textarea
                  rows={2}
                  className="w-full rounded-lg px-3 py-2 text-sm"
                  style={INPUT_STYLE}
                  value={assessNotes}
                  onChange={(e) => setAssessNotes(e.target.value)}
                  placeholder="توضیح نتیجه ارزیابی..."
                />
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs mb-1" style={{ color: 'var(--text-muted)' }}>مسیر ارزیابی</label>
                  <select
                    className="w-full rounded-lg px-3 py-2 text-sm"
                    style={INPUT_STYLE}
                    value={trackOverride}
                    onChange={(e) => setTrackOverride(e.target.value)}
                  >
                    <option value="">خودکار (بر اساس پیچیدگی)</option>
                    <option value="fast">مسیر سریع (بازنویسی دستی)</option>
                    <option value="detailed">مسیر تفصیلی (بازنویسی دستی)</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs mb-1" style={{ color: 'var(--text-muted)' }}>مسئول پیگیری</label>
                  <select
                    className="w-full rounded-lg px-3 py-2 text-sm"
                    style={INPUT_STYLE}
                    value={assignTo}
                    onChange={(e) => setAssignTo(e.target.value)}
                  >
                    <option value="">بدون تغییر</option>
                    {members.map((member) => (
                      <option key={member.id} value={String(member.id)}>{memberLabel(member)}</option>
                    ))}
                    <option value="none">لغو تخصیص</option>
                  </select>
                </div>
              </div>
              <button type="submit" disabled={assessing} className="ui-btn ui-btn-primary">
                <Send size={15} aria-hidden="true" />
                {assessing ? 'در حال ارزیابی...' : 'ثبت ارزیابی'}
              </button>
            </form>
          )}
        </section>

        {/* Request info */}
        <section className="rounded-xl shadow-sm p-5" style={CARD_STYLE}>
          <h2 className="text-base font-bold mb-1 flex items-center gap-2" style={{ color: 'var(--text)' }}>
            <Clock size={17} aria-hidden="true" />
            درخواست اطلاعات
          </h2>
          <p className="text-xs mb-3" style={{ color: 'var(--text-muted)' }}>
            وضعیت به «در انتظار اطلاعات» منتقل می‌شود؛ درخواست به‌صورت خودکار رد نمی‌شود.
          </p>
          {closedForAssess ? (
            <div className="rounded-lg px-3 py-2 text-xs" style={{ background: 'var(--surface-alt)', color: 'var(--text-muted)' }}>
              برای درخواست‌های تبدیل‌شده، ردشده یا اسپم امکان درخواست اطلاعات نیست.
            </div>
          ) : (
            <form onSubmit={requestInfo} className="space-y-3">
              <div>
                <label className="block text-xs mb-1" style={{ color: 'var(--text-muted)' }}>متن درخواست (الزامی)</label>
                <textarea
                  rows={2}
                  required
                  className="w-full rounded-lg px-3 py-2 text-sm"
                  style={INPUT_STYLE}
                  value={infoNote}
                  onChange={(e) => setInfoNote(e.target.value)}
                  placeholder="مثلاً: لطفاً مدارک مالکیت زمین و سند ارسال شود."
                />
              </div>
              <div>
                <label className="block text-xs mb-1" style={{ color: 'var(--text-muted)' }}>فیلدهای موردنیاز (با ویرگول جدا کنید)</label>
                <input
                  type="text"
                  className="w-full rounded-lg px-3 py-2 text-sm"
                  style={INPUT_STYLE}
                  value={infoFields}
                  onChange={(e) => setInfoFields(e.target.value)}
                  placeholder="province, city, document"
                />
              </div>
              <button type="submit" disabled={requesting || !infoNote.trim()} className="ui-btn ui-btn-primary">
                <Send size={15} aria-hidden="true" />
                {requesting ? 'در حال ثبت...' : 'ثبت درخواست اطلاعات'}
              </button>
            </form>
          )}
        </section>

        {/* Triage / ownership / notes */}
        <section className="rounded-xl shadow-sm p-5" style={CARD_STYLE}>
          <h2 className="text-base font-bold mb-1 flex items-center gap-2" style={{ color: 'var(--text)' }}>
            <UserCheck size={17} aria-hidden="true" />
            وضعیت، مسئول و یادداشت
          </h2>
          <p className="text-xs mb-3" style={{ color: 'var(--text-muted)' }}>
            تخصیص مسئول، موعد SLA را بر اساس سطح اولویت تنظیم می‌کند.
          </p>
          <form onSubmit={patchInquiry} className="space-y-3">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="block text-xs mb-1" style={{ color: 'var(--text-muted)' }}>تغییر وضعیت</label>
                <select
                  className="w-full rounded-lg px-3 py-2 text-sm"
                  style={INPUT_STYLE}
                  value={patchStatus}
                  onChange={(e) => setPatchStatus(e.target.value)}
                  disabled={inquiry.status === 'converted' || Boolean(inquiry.converted_lead)}
                >
                  <option value="">بدون تغییر</option>
                  <option value="triaged">بررسی‌شده</option>
                  <option value="awaiting_info">در انتظار اطلاعات</option>
                  <option value="rejected">ردشده</option>
                  <option value="spam">اسپم</option>
                </select>
              </div>
              <div>
                <label className="block text-xs mb-1" style={{ color: 'var(--text-muted)' }}>مسئول پیگیری</label>
                <select
                  className="w-full rounded-lg px-3 py-2 text-sm"
                  style={INPUT_STYLE}
                  value={patchAssignedTo}
                  onChange={(e) => setPatchAssignedTo(e.target.value)}
                >
                  <option value="">بدون مسئول</option>
                  {inquiry.assigned_to && !members.some((m) => String(m.id) === String(inquiry.assigned_to)) && (
                    <option value={String(inquiry.assigned_to)}>
                      {inquiry.assigned_to_name || `کاربر ${faNum(inquiry.assigned_to)}`}
                    </option>
                  )}
                  {members.map((member) => (
                    <option key={member.id} value={String(member.id)}>{memberLabel(member)}</option>
                  ))}
                </select>
              </div>
            </div>
            {inquiry.sla_due_at && (
              <div className="text-xs" style={{ color: 'var(--text-muted)' }}>
                موعد SLA فعلی: {formatDateTime(inquiry.sla_due_at)}
                {inquiry.assigned_at ? ` — تخصیص از ${formatDateTime(inquiry.assigned_at)}` : ''}
              </div>
            )}
            <div>
              <label className="block text-xs mb-1" style={{ color: 'var(--text-muted)' }}>یادداشت داخلی</label>
              <textarea
                rows={2}
                className="w-full rounded-lg px-3 py-2 text-sm"
                style={INPUT_STYLE}
                value={patchNotes}
                onChange={(e) => setPatchNotes(e.target.value)}
              />
            </div>
            <button type="submit" disabled={patching} className="ui-btn ui-btn-primary">
              {patching ? 'در حال ذخیره...' : 'ذخیره تغییرات'}
            </button>
          </form>
        </section>

        {/* Convert */}
        <section className="rounded-xl shadow-sm p-5" style={CARD_STYLE}>
          <h2 className="text-base font-bold mb-1 flex items-center gap-2" style={{ color: 'var(--text)' }}>
            <CheckCircle2 size={17} aria-hidden="true" />
            تبدیل به سرنخ
          </h2>
          <p className="text-xs mb-3" style={{ color: 'var(--text-muted)' }}>
            با تبدیل، یک سرنخ در CRM ساخته و سایت‌های درخواست به سایت‌های سرنخ متصل می‌شوند.
          </p>
          {inquiry.converted_lead ? (
            <div className="rounded-lg p-3 text-sm" style={{ background: 'var(--success-soft)', color: 'var(--success)' }}>
              این درخواست به سرنخ{' '}
              <Link to={`/leads/${inquiry.converted_lead}`} className="font-bold underline">
                {inquiry.converted_lead_code || `#${faNum(inquiry.converted_lead)}`}
              </Link>{' '}
              تبدیل شده است.
              {inquiry.converted_at ? ` (${formatDateTime(inquiry.converted_at)})` : ''}
            </div>
          ) : inquiry.status === 'converted' ? (
            <div className="rounded-lg p-3 text-xs" style={{ background: 'var(--surface-alt)', color: 'var(--text-muted)' }}>
              این درخواست در وضعیت «تبدیل‌شده» است اما سرنخ مرتبط حذف شده است.
            </div>
          ) : !canConvert ? (
            <div className="rounded-lg p-3 text-xs" style={{ background: 'var(--surface-alt)', color: 'var(--text-muted)' }}>
              درخواست ردشده یا اسپم باید ابتدا به وضعیت بررسی‌شده برگردد.
            </div>
          ) : (
            <div className="space-y-3">
              <div>
                <label className="block text-xs mb-1" style={{ color: 'var(--text-muted)' }}>مالک سرنخ</label>
                <select
                  className="w-full rounded-lg px-3 py-2 text-sm"
                  style={INPUT_STYLE}
                  value={convertOwner}
                  onChange={(e) => setConvertOwner(e.target.value)}
                >
                  <option value="">خودم</option>
                  {members.map((member) => (
                    <option key={member.id} value={String(member.id)}>{memberLabel(member)}</option>
                  ))}
                </select>
              </div>
              <button type="button" onClick={convertInquiry} disabled={converting} className="ui-btn ui-btn-primary">
                <CheckCircle2 size={15} aria-hidden="true" />
                {converting ? 'در حال تبدیل...' : 'تبدیل به سرنخ'}
              </button>
            </div>
          )}
        </section>
      </div>
    </div>
  )
}
