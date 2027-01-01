import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { Briefcase, FileSignature, Plus, RefreshCw, Search } from 'lucide-react'
import { fetchAll } from '../../lib/fetchAll'
import { useAuth } from '../../context/AuthContext'
import { faNum, formatDateTime } from '../../lib/format'
import {
  ANCHOR_LABELS,
  CONTRACT_STATUS_LABELS,
  CONTRACT_STATUS_STYLES,
  PROPOSAL_STATUS_LABELS,
  PROPOSAL_STATUS_STYLES,
  anchorSummary,
  canWriteCommercial,
  flattenErrors,
  formatMoneyValue,
  proposalCode,
  proposalTitle,
} from '../../lib/commercial'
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

const PROPOSAL_STATUS_OPTIONS = ['draft', 'submitted', 'accepted', 'rejected', 'cancelled']
const CONTRACT_STATUS_OPTIONS = ['draft', 'active', 'signed', 'closed', 'cancelled']

function StatCard({ label, value, accent }) {
  return (
    <div className="rounded-xl px-4 py-3" style={CARD_STYLE}>
      <div className="text-[11px]" style={{ color: 'var(--text-muted)' }}>{label}</div>
      <div className="text-2xl font-extrabold mt-1" style={{ color: accent || 'var(--text)' }}>{faNum(value)}</div>
    </div>
  )
}

export default function CommercialPage() {
  const { user } = useAuth()
  const navigate = useNavigate()
  const canWrite = canWriteCommercial(user)

  const [searchParams, setSearchParams] = useSearchParams()
  const [tab, setTab] = useState('proposals')
  const [proposals, setProposals] = useState([])
  const [contracts, setContracts] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState('')
  const [anchorFilter, setAnchorFilter] = useState('')
  const [contractStatusFilter, setContractStatusFilter] = useState('')

  const [proposalFormOpen, setProposalFormOpen] = useState(false)
  const [proposalAnchor, setProposalAnchor] = useState({})
  const [contractForm, setContractForm] = useState({ open: false, proposalId: null })

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const [proposalRows, contractRows] = await Promise.all([
        fetchAll('/commercial/proposals/'),
        fetchAll('/commercial/contracts/'),
      ])
      setProposals(proposalRows)
      setContracts(contractRows)
    } catch (err) {
      setError(flattenErrors(err, 'خطا در دریافت اطلاعات تجاری.'))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    load()
  }, [load])

  useEffect(() => {
    if (!canWrite) return
    if (searchParams.get('new') === '1') {
      const anchor = {}
      for (const key of ['inquiry', 'lead', 'project']) {
        const value = searchParams.get(key)
        if (value) anchor[key] = value
      }
      setTab('proposals')
      setProposalAnchor(anchor)
      setProposalFormOpen(true)
      setSearchParams({}, { replace: true })
    } else if (searchParams.get('contractFor')) {
      const proposalId = searchParams.get('contractFor')
      setTab('contracts')
      setContractForm({ open: true, proposalId })
      setSearchParams({}, { replace: true })
    }
  }, [searchParams, setSearchParams, canWrite])

  const stats = useMemo(() => ({
    total: proposals.length,
    pending: proposals.filter((item) => item.status === 'submitted').length,
    accepted: proposals.filter((item) => item.status === 'accepted').length,
    contracts: contracts.length,
  }), [proposals, contracts])

  const contractProposalIds = useMemo(
    () => new Set(contracts.map((row) => row.proposal).filter(Boolean)),
    [contracts],
  )

  const term = search.trim().toLowerCase()

  const filteredProposals = useMemo(() => proposals.filter((item) => {
    if (statusFilter && item.status !== statusFilter) return false
    if (anchorFilter && !item[anchorFilter]) return false
    if (term) {
      const haystack = [
        proposalCode(item),
        proposalTitle(item),
        item.current_version_detail?.scope_summary,
        item.inquiry_label,
        item.lead_label,
        item.project_label,
        item.created_by_name,
      ].filter(Boolean).join(' ').toLowerCase()
      if (!haystack.includes(term)) return false
    }
    return true
  }), [proposals, statusFilter, anchorFilter, term])

  const filteredContracts = useMemo(() => contracts.filter((item) => {
    if (contractStatusFilter && item.status !== contractStatusFilter) return false
    if (term) {
      const haystack = [
        item.contract_number,
        item.notes,
        item.created_by_name,
        item.proposal_label,
      ].filter(Boolean).join(' ').toLowerCase()
      if (!haystack.includes(term)) return false
    }
    return true
  }), [contracts, contractStatusFilter, term])

  function openCreateProposal() {
    setNotice('')
    setProposalAnchor({})
    setProposalFormOpen(true)
  }

  function openCreateContract() {
    setNotice('')
    setContractForm({ open: true, proposalId: null })
  }

  function handleProposalSaved(saved) {
    setProposalFormOpen(false)
    setProposalAnchor({})
    if (saved?.id) navigate(`/commercial/proposals/${saved.id}`)
    else {
      setNotice('پیشنهاد تجاری ثبت شد.')
      load()
    }
  }

  function handleContractSaved(saved) {
    setContractForm({ open: false, proposalId: null })
    if (saved?.id) navigate(`/commercial/contracts/${saved.id}`)
    else {
      setNotice('قرارداد ایجاد شد.')
      load()
    }
  }

  return (
    <div dir="rtl" className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold flex items-center gap-2" style={{ color: 'var(--text)' }}>
            <Briefcase size={20} aria-hidden="true" />
            تجاری — پیشنهادها و قراردادها
          </h1>
          <p className="text-xs mt-1" style={{ color: 'var(--text-muted)' }}>
            پیشنهادهای نسخه‌بندی‌شده، تأیید دستی و قراردادهای مبتنی بر پیشنهاد پذیرفته‌شده همراه با بسته‌ها و سایت‌های قرارداد.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button type="button" onClick={load} disabled={loading} className="ui-btn ui-btn-ghost">
            <RefreshCw size={15} aria-hidden="true" />
            بروزرسانی
          </button>
          {canWrite && (
            <>
              <button type="button" onClick={openCreateProposal} className="ui-btn ui-btn-primary">
                <Plus size={16} aria-hidden="true" />
                پیشنهاد جدید
              </button>
              <button type="button" onClick={openCreateContract} className="ui-btn ui-btn-ghost">
                <Plus size={16} aria-hidden="true" />
                قرارداد جدید
              </button>
            </>
          )}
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

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
        <StatCard label="کل پیشنهادها" value={stats.total} />
        <StatCard label="در انتظار تصمیم" value={stats.pending} accent="var(--warning)" />
        <StatCard label="پذیرفته‌شده" value={stats.accepted} accent="var(--success)" />
        <StatCard label="قراردادها" value={stats.contracts} />
      </div>

      <section className="rounded-xl shadow-sm p-4 space-y-3" style={CARD_STYLE}>
        <div className="flex flex-wrap items-center gap-1" style={{ borderBottom: '1px solid var(--border)' }} role="tablist" aria-label="بخش‌های تجاری">
          <button
            type="button"
            role="tab"
            aria-selected={tab === 'proposals'}
            onClick={() => setTab('proposals')}
            className="px-3 py-2 text-sm font-medium cursor-pointer inline-flex items-center gap-1.5"
            style={{
              color: tab === 'proposals' ? 'var(--brand)' : 'var(--text-muted)',
              borderBottom: tab === 'proposals' ? '2px solid var(--brand)' : '2px solid transparent',
              background: 'transparent',
            }}
          >
            <Briefcase size={15} aria-hidden="true" />
            پیشنهادها ({faNum(proposals.length)})
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={tab === 'contracts'}
            onClick={() => setTab('contracts')}
            className="px-3 py-2 text-sm font-medium cursor-pointer inline-flex items-center gap-1.5"
            style={{
              color: tab === 'contracts' ? 'var(--brand)' : 'var(--text-muted)',
              borderBottom: tab === 'contracts' ? '2px solid var(--brand)' : '2px solid transparent',
              background: 'transparent',
            }}
          >
            <FileSignature size={15} aria-hidden="true" />
            قراردادها ({faNum(contracts.length)})
          </button>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-12 gap-2">
          <div className="relative md:col-span-5">
            <span className="absolute right-3 top-1/2 -translate-y-1/2" style={{ color: 'var(--text-muted)' }} aria-hidden="true">
              <Search size={16} />
            </span>
            <input
              type="search"
              className="ui-input pr-9"
              style={INPUT_STYLE}
              placeholder={tab === 'proposals'
                ? 'جستجو در عنوان، لنگر، ایجادکننده...'
                : 'جستجو در شماره قرارداد، یادداشت...'}
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              aria-label="جستجو در بخش تجاری"
            />
          </div>
          {tab === 'proposals' ? (
            <>
              <select
                className="ui-input md:col-span-3"
                style={INPUT_STYLE}
                value={statusFilter}
                onChange={(event) => setStatusFilter(event.target.value)}
                aria-label="فیلتر وضعیت پیشنهاد"
              >
                <option value="">همه وضعیت‌ها</option>
                {PROPOSAL_STATUS_OPTIONS.map((status) => (
                  <option key={status} value={status}>{PROPOSAL_STATUS_LABELS[status]}</option>
                ))}
              </select>
              <select
                className="ui-input md:col-span-3"
                style={INPUT_STYLE}
                value={anchorFilter}
                onChange={(event) => setAnchorFilter(event.target.value)}
                aria-label="فیلتر نوع لنگر"
              >
                <option value="">همه لنگرها</option>
                {Object.entries(ANCHOR_LABELS).map(([value, label]) => (
                  <option key={value} value={value}>{label}</option>
                ))}
              </select>
              <div className="md:col-span-1 flex items-center justify-end text-xs" style={{ color: 'var(--text-muted)' }}>
                {faNum(filteredProposals.length)} مورد
              </div>
            </>
          ) : (
            <>
              <select
                className="ui-input md:col-span-3"
                style={INPUT_STYLE}
                value={contractStatusFilter}
                onChange={(event) => setContractStatusFilter(event.target.value)}
                aria-label="فیلتر وضعیت قرارداد"
              >
                <option value="">همه وضعیت‌ها</option>
                {CONTRACT_STATUS_OPTIONS.map((status) => (
                  <option key={status} value={status}>{CONTRACT_STATUS_LABELS[status]}</option>
                ))}
              </select>
              <div className="md:col-span-4 flex items-center justify-end text-xs" style={{ color: 'var(--text-muted)' }}>
                {faNum(filteredContracts.length)} مورد
              </div>
            </>
          )}
        </div>

        {loading && proposals.length === 0 && contracts.length === 0 ? (
          <div className="py-12 text-center text-sm" style={{ color: 'var(--text-muted)' }}>در حال بارگذاری...</div>
        ) : tab === 'proposals' ? (
          proposals.length === 0 ? (
            <div className="py-12 text-center space-y-3">
              <Briefcase size={36} className="mx-auto" style={{ color: 'var(--text-muted)' }} aria-hidden="true" />
              <p className="text-sm font-medium" style={{ color: 'var(--text)' }}>هنوز پیشنهاد تجاری ثبت نشده است.</p>
              <p className="text-xs" style={{ color: 'var(--text-muted)' }}>
                از صفحه درخواست، سرنخ یا پروژه نیز می‌توانید پیشنهاد تجاری متصل ایجاد کنید.
              </p>
              {canWrite && (
                <button type="button" onClick={openCreateProposal} className="ui-btn ui-btn-primary">
                  <Plus size={16} aria-hidden="true" />
                  ایجاد اولین پیشنهاد
                </button>
              )}
            </div>
          ) : filteredProposals.length === 0 ? (
            <div className="py-10 text-center text-sm" style={{ color: 'var(--text-muted)' }}>
              موردی با این فیلترها یافت نشد.
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm min-w-[900px]">
                <thead>
                  <tr style={{ color: 'var(--text-muted)', borderBottom: '1px solid var(--border)' }}>
                    <th className="text-right py-2.5 px-3 font-medium">پیشنهاد</th>
                    <th className="text-right py-2.5 px-3 font-medium">نسخه‌ها</th>
                    <th className="text-right py-2.5 px-3 font-medium">وضعیت</th>
                    <th className="text-right py-2.5 px-3 font-medium">تاریخ پذیرش</th>
                    <th className="text-right py-2.5 px-3 font-medium">ایجادکننده</th>
                    <th className="text-right py-2.5 px-3 font-medium"></th>
                  </tr>
                </thead>
                <tbody>
                  {filteredProposals.map((item) => {
                    const anchors = anchorSummary(item)
                    return (
                      <tr key={item.id} style={{ borderBottom: '1px solid var(--border)', color: 'var(--text)' }}>
                        <td className="py-3 px-3 align-top">
                          <Link to={`/commercial/proposals/${item.id}`} className="font-bold ui-link">
                            {proposalTitle(item)}
                          </Link>
                          <div className="text-[11px] mt-0.5 flex flex-wrap items-center gap-2" style={{ color: 'var(--text-muted)' }}>
                            <span dir="ltr">{proposalCode(item)}</span>
                            {anchors.map((anchor) => (
                              <span
                                key={anchor.field}
                                className="ui-chip"
                                style={{ background: 'var(--surface-alt)', color: 'var(--text-muted)', border: '1px solid var(--border)' }}
                                title={`${anchor.label}: ${anchor.text}`}
                              >
                                {anchor.label}: {anchor.text}
                              </span>
                            ))}
                          </div>
                        </td>
                        <td className="py-3 px-3 align-top">
                          {faNum(item.versions_count || 0)}
                        </td>
                        <td className="py-3 px-3 align-top">
                          <span className={`ui-chip ${PROPOSAL_STATUS_STYLES[item.status] || ''}`}>
                            {PROPOSAL_STATUS_LABELS[item.status] || item.status_display || item.status}
                          </span>
                        </td>
                        <td className="py-3 px-3 align-top text-xs" style={{ color: 'var(--text-muted)' }}>
                          {item.accepted_at ? formatDateTime(item.accepted_at) : '—'}
                        </td>
                        <td className="py-3 px-3 align-top text-xs">
                          {item.created_by_name || '—'}
                        </td>
                        <td className="py-3 px-3 align-top text-left whitespace-nowrap">
                          {item.status === 'accepted' && canWrite && !contractProposalIds.has(item.id) && (
                            <button
                              type="button"
                              className="ui-btn ui-btn-ghost min-h-9 py-1 px-3 text-xs ml-1"
                              onClick={() => setContractForm({ open: true, proposalId: String(item.id) })}
                            >
                              ایجاد قرارداد
                            </button>
                          )}
                          <Link to={`/commercial/proposals/${item.id}`} className="ui-btn ui-btn-ghost min-h-9 py-1 px-3 text-xs">
                            مشاهده
                          </Link>
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          )
        ) : contracts.length === 0 ? (
          <div className="py-12 text-center space-y-3">
            <FileSignature size={36} className="mx-auto" style={{ color: 'var(--text-muted)' }} aria-hidden="true" />
            <p className="text-sm font-medium" style={{ color: 'var(--text)' }}>هنوز قراردادی ثبت نشده است.</p>
            <p className="text-xs" style={{ color: 'var(--text-muted)' }}>
              قرارداد فقط از پیشنهاد پذیرفته‌شده ایجاد می‌شود.
            </p>
            {canWrite && (
              <button type="button" onClick={openCreateContract} className="ui-btn ui-btn-primary">
                <Plus size={16} aria-hidden="true" />
                ایجاد اولین قرارداد
              </button>
            )}
          </div>
        ) : filteredContracts.length === 0 ? (
          <div className="py-10 text-center text-sm" style={{ color: 'var(--text-muted)' }}>
            موردی با این فیلترها یافت نشد.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm min-w-[820px]">
              <thead>
                <tr style={{ color: 'var(--text-muted)', borderBottom: '1px solid var(--border)' }}>
                  <th className="text-right py-2.5 px-3 font-medium">شماره قرارداد</th>
                  <th className="text-right py-2.5 px-3 font-medium">پیشنهاد</th>
                  <th className="text-right py-2.5 px-3 font-medium">وضعیت</th>
                  <th className="text-right py-2.5 px-3 font-medium">مبلغ کل</th>
                  <th className="text-right py-2.5 px-3 font-medium">تاریخ امضا</th>
                  <th className="text-right py-2.5 px-3 font-medium"></th>
                </tr>
              </thead>
              <tbody>
                {filteredContracts.map((item) => (
                  <tr key={item.id} style={{ borderBottom: '1px solid var(--border)', color: 'var(--text)' }}>
                    <td className="py-3 px-3 align-top">
                      <Link to={`/commercial/contracts/${item.id}`} className="font-bold ui-link" dir="ltr">
                        {item.contract_number}
                      </Link>
                      <div className="text-[11px] mt-0.5" style={{ color: 'var(--text-muted)' }}>
                        ایجاد: {item.created_by_name || '—'}
                      </div>
                    </td>
                    <td className="py-3 px-3 align-top text-xs">
                      {item.proposal ? (
                        <Link to={`/commercial/proposals/${item.proposal}`} className="ui-link" dir="ltr">
                          {item.proposal_label || `PROP-${item.proposal}`}
                        </Link>
                      ) : '—'}
                    </td>
                    <td className="py-3 px-3 align-top">
                      <span className={`ui-chip ${CONTRACT_STATUS_STYLES[item.status] || ''}`}>
                        {CONTRACT_STATUS_LABELS[item.status] || item.status_display || item.status}
                      </span>
                    </td>
                    <td className="py-3 px-3 align-top text-xs font-medium">
                      {formatMoneyValue(item.total_amount, item.currency)}
                    </td>
                    <td className="py-3 px-3 align-top text-xs" style={{ color: 'var(--text-muted)' }}>
                      {item.signed_at ? formatDateTime(item.signed_at) : '—'}
                    </td>
                    <td className="py-3 px-3 align-top text-left">
                      <Link to={`/commercial/contracts/${item.id}`} className="ui-btn ui-btn-ghost min-h-9 py-1 px-3 text-xs">
                        مشاهده
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {proposalFormOpen && (
        <ProposalForm
          mode="create"
          initialAnchor={proposalAnchor}
          onClose={() => {
            setProposalFormOpen(false)
            setProposalAnchor({})
          }}
          onSaved={handleProposalSaved}
        />
      )}
      {contractForm.open && (
        <ContractForm
          mode="create"
          proposalId={contractForm.proposalId}
          onClose={() => setContractForm({ open: false, proposalId: null })}
          onSaved={handleContractSaved}
        />
      )}
    </div>
  )
}
