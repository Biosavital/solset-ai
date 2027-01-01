import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import {
  ArrowRight,
  Briefcase,
  FilePlus2,
  Pencil,
  Plus,
  Printer,
  Trash2,
} from 'lucide-react'
import api from '../../api/client'
import { fetchAll } from '../../lib/fetchAll'
import { useAuth } from '../../context/AuthContext'
import { faNum, formatDateTime } from '../../lib/format'
import {
  ANCHOR_FIELDS,
  ANCHOR_LABELS,
  PROPOSAL_STATUS_LABELS,
  PROPOSAL_STATUS_STYLES,
  anchorLink,
  anchorSummary,
  canWriteCommercial,
  flattenErrors,
  formatMoneyValue,
  proposalCode,
  proposalTitle,
} from '../../lib/commercial'
import ProposalVersionCard from '../../components/commercial/ProposalVersionCard'
import ProposalPrintView from '../../components/commercial/ProposalPrintView'
import Modal from '../../components/engineering/Modal'
import ProposalForm from './ProposalForm'
import ContractForm from './ContractForm'

const CARD_STYLE = {
  background: 'var(--surface)',
  border: '1px solid var(--border)',
}

const INPUT_STYLE = {
  background: 'var(--surface-alt)',
  color: 'var(--text)',
  border: '1px solid var(--border)',
}

function anchorOptionLabel(item, type) {
  if (type === 'inquiry') {
    return `${item.reference || ''} — ${item.title || ''}`.replace(/^ — /, '') || `درخواست #${item.id}`
  }
  if (type === 'lead') {
    return `${item.code || ''} — ${item.title || ''}`.replace(/^ — /, '') || `سرنخ #${item.id}`
  }
  return `${item.code || ''} — ${item.name || ''}`.replace(/^ — /, '') || `پروژه #${item.id}`
}

export default function ProposalDetailPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const { user } = useAuth()
  const canWrite = canWriteCommercial(user)

  const [proposal, setProposal] = useState(null)
  const [linkedContract, setLinkedContract] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [actionError, setActionError] = useState('')
  const [busyKey, setBusyKey] = useState('')

  const [versionFormOpen, setVersionFormOpen] = useState(false)
  const [contractFormOpen, setContractFormOpen] = useState(false)
  const [printVersionId, setPrintVersionId] = useState(null)

  const [anchorsOpen, setAnchorsOpen] = useState(false)
  const [anchorForm, setAnchorForm] = useState({ inquiry: '', lead: '', project: '' })
  const [anchorRefs, setAnchorRefs] = useState({ inquiries: [], leads: [], projects: [] })
  const [anchorSaving, setAnchorSaving] = useState(false)
  const [anchorError, setAnchorError] = useState('')

  const load = useCallback(async (silent = false) => {
    if (!silent) setLoading(true)
    setError('')
    try {
      const { data } = await api.get(`/commercial/proposals/${id}/`)
      setProposal(data)
      try {
        const contracts = await fetchAll('/commercial/contracts/', { proposal: id })
        setLinkedContract(contracts[0] || null)
      } catch {
        setLinkedContract(null)
      }
    } catch (err) {
      if (err.response?.status === 404) {
        setError('پیشنهاد تجاری یافت نشد.')
      } else {
        setError(flattenErrors(err, 'خطا در دریافت اطلاعات پیشنهاد.'))
      }
      setProposal(null)
    } finally {
      setLoading(false)
    }
  }, [id])

  useEffect(() => {
    load()
  }, [load])

  const versions = useMemo(() => {
    const rows = Array.isArray(proposal?.versions) ? [...proposal.versions] : []
    if (!rows.length && proposal?.current_version_detail) {
      rows.push(proposal.current_version_detail)
    }
    return rows.sort((a, b) => (b.version_no || 0) - (a.version_no || 0))
  }, [proposal])

  const printVersion = useMemo(
    () => (printVersionId ? versions.find((version) => version.id === printVersionId) || null : null),
    [versions, printVersionId],
  )

  if (loading && !proposal) {
    return (
      <div dir="rtl" className="p-8 text-center text-sm" style={{ color: 'var(--text-muted)' }}>
        در حال بارگذاری...
      </div>
    )
  }

  if (error && !proposal) {
    return (
      <div dir="rtl" className="space-y-3">
        <Link to="/commercial" className="ui-link inline-flex items-center gap-1.5 text-sm">
          <ArrowRight size={16} aria-hidden="true" />
          بازگشت به بخش تجاری
        </Link>
        <div className="rounded-xl px-4 py-3 text-sm" style={{ background: 'var(--danger-soft)', color: 'var(--danger)' }} role="alert">
          {error}
        </div>
      </div>
    )
  }

  if (!proposal) return null

  const canEdit = Boolean(proposal.can_edit) && canWrite
  const anchors = anchorSummary(proposal)
  const currentVersion = proposal.current_version_detail || versions[0] || null
  const currentVersionId = proposal.current_version || currentVersion?.id || null

  async function submitVersion(version) {
    setBusyKey(`submit-${version.id}`)
    setActionError('')
    setNotice('')
    try {
      await api.post(`/commercial/proposals/${id}/submit-version/`, { version_id: version.id })
      setNotice(`نسخه ${faNum(version.version_no)} برای تصمیم ارسال شد.`)
      await load(true)
    } catch (err) {
      setActionError(flattenErrors(err, 'خطا در ارسال نسخه برای تصمیم.'))
    } finally {
      setBusyKey('')
    }
  }

  async function decideVersion(version, decision, note) {
    setBusyKey(`decide-${version.id}`)
    setActionError('')
    setNotice('')
    try {
      await api.post(`/commercial/proposals/${id}/decide-version/`, {
        version_id: version.id,
        decision,
        note: note || '',
      })
      setNotice(
        decision === 'approved'
          ? `نسخه ${faNum(version.version_no)} تأیید شد.`
          : `نسخه ${faNum(version.version_no)} رد شد.`,
      )
      await load(true)
    } catch (err) {
      setActionError(flattenErrors(err, 'خطا در ثبت تصمیم.'))
    } finally {
      setBusyKey('')
    }
  }

  async function handleDeleteProposal() {
    if (!window.confirm('این پیشنهاد تجاری و همه نسخه‌های آن حذف شود؟')) return
    setBusyKey('delete')
    setActionError('')
    try {
      await api.delete(`/commercial/proposals/${id}/`)
      navigate('/commercial')
    } catch (err) {
      setActionError(flattenErrors(err, 'خطا در حذف پیشنهاد.'))
    } finally {
      setBusyKey('')
    }
  }

  function openAnchors() {
    setAnchorError('')
    setAnchorForm({
      inquiry: proposal.inquiry ? String(proposal.inquiry) : '',
      lead: proposal.lead ? String(proposal.lead) : '',
      project: proposal.project ? String(proposal.project) : '',
    })
    setAnchorsOpen(true)
    Promise.all([
      fetchAll('/crm/inquiries/').catch(() => []),
      fetchAll('/crm/leads/').catch(() => []),
      fetchAll('/projects/').catch(() => []),
    ]).then(([inquiries, leads, projects]) => {
      setAnchorRefs({ inquiries, leads, projects })
    })
  }

  async function saveAnchors(event) {
    event.preventDefault()
    setAnchorError('')
    if (!anchorForm.inquiry && !anchorForm.lead && !anchorForm.project) {
      setAnchorError('پیشنهاد باید به حداقل یکی از درخواست، سرنخ یا پروژه متصل باشد.')
      return
    }
    setAnchorSaving(true)
    try {
      await api.patch(`/commercial/proposals/${id}/`, {
        inquiry: anchorForm.inquiry ? Number(anchorForm.inquiry) : null,
        lead: anchorForm.lead ? Number(anchorForm.lead) : null,
        project: anchorForm.project || null,
      })
      setAnchorsOpen(false)
      setNotice('لنگرهای پیشنهاد به‌روزرسانی شد.')
      await load(true)
    } catch (err) {
      setAnchorError(flattenErrors(err, 'خطا در ذخیره لنگرها.'))
    } finally {
      setAnchorSaving(false)
    }
  }

  const anchorRefOptions = {
    inquiry: anchorRefs.inquiries,
    lead: anchorRefs.leads,
    project: anchorRefs.projects,
  }

  return (
    <div dir="rtl" className="space-y-4">
      <Link to="/commercial" className="ui-link inline-flex items-center gap-1.5 text-sm">
        <ArrowRight size={16} aria-hidden="true" />
        بازگشت به بخش تجاری
      </Link>

      {notice && (
        <div className="rounded-xl px-4 py-3 text-sm" style={{ background: 'var(--success-soft)', color: 'var(--success)' }} role="status">
          {notice}
        </div>
      )}
      {actionError && (
        <div className="rounded-xl px-4 py-3 text-sm" style={{ background: 'var(--danger-soft)', color: 'var(--danger)' }} role="alert">
          {actionError}
        </div>
      )}

      <section className="rounded-xl shadow-sm p-5 space-y-4" style={CARD_STYLE}>
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="min-w-0">
            <h1 className="text-xl font-bold flex flex-wrap items-center gap-2" style={{ color: 'var(--text)' }}>
              <Briefcase size={20} aria-hidden="true" />
              {currentVersion?.title || proposalTitle(proposal)}
            </h1>
            <div className="flex flex-wrap items-center gap-2 mt-2">
              <span className="text-[11px]" dir="ltr" style={{ color: 'var(--text-muted)' }}>
                {proposalCode(proposal)}
              </span>
              <span className={`ui-chip ${PROPOSAL_STATUS_STYLES[proposal.status] || ''}`}>
                {PROPOSAL_STATUS_LABELS[proposal.status] || proposal.status_display || proposal.status}
              </span>
              {anchors.map((anchor) => {
                const to = anchorLink(proposal, anchor.field)
                const chipStyle = {
                  background: 'var(--surface-alt)',
                  color: 'var(--text-muted)',
                  border: '1px solid var(--border)',
                  textDecoration: 'none',
                }
                return to ? (
                  <Link key={anchor.field} to={to} className="ui-chip" style={chipStyle}>
                    {anchor.label}: {anchor.text}
                  </Link>
                ) : (
                  <span key={anchor.field} className="ui-chip" style={chipStyle}>
                    {anchor.label}: {anchor.text}
                  </span>
                )
              })}
            </div>
            <div className="text-[11px] mt-2 flex flex-wrap gap-x-4 gap-y-1" style={{ color: 'var(--text-muted)' }}>
              <span>ایجادکننده: {proposal.created_by_name || '—'}</span>
              <span>تاریخ ایجاد: {formatDateTime(proposal.created_at)}</span>
              {proposal.accepted_at && (
                <span>
                  پذیرش: {proposal.accepted_by_name || '—'} — {formatDateTime(proposal.accepted_at)}
                </span>
              )}
              {currentVersion && (
                <span>
                  مبلغ نسخه جاری:{' '}
                  {formatMoneyValue(
                    currentVersion.total_amount,
                    currentVersion.currency,
                    currentVersion.currency_display,
                  )}
                </span>
              )}
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {currentVersion && (
              <button
                type="button"
                className="ui-btn ui-btn-ghost"
                onClick={() => setPrintVersionId(currentVersion.id)}
              >
                <Printer size={15} aria-hidden="true" />
                چاپ / PDF
              </button>
            )}
            {canEdit && (
              <>
                <button
                  type="button"
                  className="ui-btn ui-btn-ghost"
                  onClick={openAnchors}
                  disabled={busyKey !== ''}
                >
                  <Pencil size={15} aria-hidden="true" />
                  ویرایش لنگرها
                </button>
                <button
                  type="button"
                  className="ui-btn ui-btn-primary"
                  onClick={() => setVersionFormOpen(true)}
                  disabled={busyKey !== ''}
                >
                  <FilePlus2 size={15} aria-hidden="true" />
                  نسخه جدید
                </button>
                <button
                  type="button"
                  className="ui-btn ui-btn-ghost"
                  onClick={handleDeleteProposal}
                  disabled={busyKey !== ''}
                  style={{ color: 'var(--danger)', borderColor: 'var(--danger)' }}
                >
                  <Trash2 size={15} aria-hidden="true" />
                  حذف
                </button>
              </>
            )}
            {linkedContract ? (
              <Link
                to={`/commercial/contracts/${linkedContract.id}`}
                className="ui-btn ui-btn-primary"
              >
                مشاهده قرارداد {linkedContract.contract_number}
              </Link>
            ) : proposal.status === 'accepted' && canWrite ? (
              <button
                type="button"
                className="ui-btn ui-btn-primary"
                onClick={() => setContractFormOpen(true)}
              >
                <Plus size={15} aria-hidden="true" />
                ایجاد قرارداد
              </button>
            ) : null}
          </div>
        </div>
      </section>

      <section className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-base font-bold" style={{ color: 'var(--text)' }}>
            نسخه‌ها و گردش تصمیم ({faNum(versions.length)})
          </h2>
          <span className="text-[11px]" style={{ color: 'var(--text-muted)' }}>
            تأیید پیشنهاد تک‌مرحله‌ای است و توسط ایجادکننده همان پیشنهاد مجاز نیست.
          </span>
        </div>
        {versions.length === 0 ? (
          <p className="text-xs rounded-xl p-6 text-center" style={{ ...CARD_STYLE, color: 'var(--text-muted)' }}>
            هنوز نسخه‌ای برای این پیشنهاد ثبت نشده است.
          </p>
        ) : (
          <div className="space-y-3">
            {versions.map((version) => (
              <ProposalVersionCard
                key={version.id}
                version={version}
                proposal={proposal}
                canWrite={canWrite}
                busy={busyKey !== ''}
                isCurrent={version.id === currentVersionId}
                onSubmit={submitVersion}
                onDecide={decideVersion}
                onPrint={(target) => setPrintVersionId(target.id)}
              />
            ))}
          </div>
        )}
      </section>

      {versionFormOpen && (
        <ProposalForm
          mode="version"
          proposal={proposal}
          onClose={() => setVersionFormOpen(false)}
          onSaved={(saved) => {
            setVersionFormOpen(false)
            setNotice(`نسخه ${faNum(saved.version_no)} به‌صورت پیش‌نویس ثبت شد.`)
            load(true)
          }}
        />
      )}

      {contractFormOpen && (
        <ContractForm
          mode="create"
          proposalId={id}
          onClose={() => setContractFormOpen(false)}
          onSaved={(saved) => {
            setContractFormOpen(false)
            if (saved?.id) navigate(`/commercial/contracts/${saved.id}`)
          }}
        />
      )}

      {anchorsOpen && (
        <Modal
          title="ویرایش لنگرهای پیشنهاد"
          subtitle="پیشنهاد باید حداقل به یکی از درخواست، سرنخ یا پروژه متصل باشد."
          onClose={() => {
            if (!anchorSaving) setAnchorsOpen(false)
          }}
          size="md"
        >
          <form onSubmit={saveAnchors} className="space-y-3">
            {ANCHOR_FIELDS.map((field) => (
              <div key={field}>
                <label className="block text-xs mb-1" style={{ color: 'var(--text-muted)' }}>
                  {ANCHOR_LABELS[field]}
                </label>
                <select
                  className="ui-input"
                  style={INPUT_STYLE}
                  value={anchorForm[field]}
                  onChange={(event) => setAnchorForm({ ...anchorForm, [field]: event.target.value })}
                >
                  <option value="">بدون اتصال</option>
                  {anchorRefOptions[field].map((item) => (
                    <option key={item.id} value={String(item.id)}>
                      {anchorOptionLabel(item, field)}
                    </option>
                  ))}
                </select>
              </div>
            ))}
            {anchorError && (
              <div className="rounded-lg p-3 text-xs" style={{ background: 'var(--danger-soft)', color: 'var(--danger)' }} role="alert">
                {anchorError}
              </div>
            )}
            <div className="flex justify-end gap-2 pt-1">
              <button
                type="button"
                className="ui-btn ui-btn-ghost"
                disabled={anchorSaving}
                onClick={() => setAnchorsOpen(false)}
              >
                انصراف
              </button>
              <button type="submit" className="ui-btn ui-btn-primary" disabled={anchorSaving}>
                {anchorSaving ? 'در حال ذخیره...' : 'ذخیره لنگرها'}
              </button>
            </div>
          </form>
        </Modal>
      )}

      {printVersion && (
        <ProposalPrintView
          proposal={proposal}
          version={printVersion}
          onClose={() => setPrintVersionId(null)}
        />
      )}
    </div>
  )
}
