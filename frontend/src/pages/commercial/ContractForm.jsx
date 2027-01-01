import { useEffect, useState } from 'react'
import { Save } from 'lucide-react'
import api from '../../api/client'
import { fetchAll } from '../../lib/fetchAll'
import Modal from '../../components/engineering/Modal'
import {
  CURRENCY_LABELS,
  CURRENCY_OPTIONS,
  flattenErrors,
  formatMoneyValue,
  proposalCode,
  proposalTitle,
} from '../../lib/commercial'

const INPUT_STYLE = {
  background: 'var(--surface-alt)',
  color: 'var(--text)',
  border: '1px solid var(--border)',
}

function proposalDefaults(proposal) {
  const version = proposal?.current_version_detail
  return {
    totalAmount: version?.total_amount !== undefined && version?.total_amount !== null
      ? String(version.total_amount)
      : '',
    currency: version?.currency || 'IRT',
  }
}

export default function ContractForm({
  mode = 'create',
  proposalId = null,
  contract = null,
  onClose,
  onSaved,
}) {
  const [proposalOptions, setProposalOptions] = useState([])
  const [fixedProposal, setFixedProposal] = useState(null)
  const [selectedId, setSelectedId] = useState(proposalId ? String(proposalId) : '')
  const [loading, setLoading] = useState(mode === 'create')

  const [totalAmount, setTotalAmount] = useState(
    contract?.total_amount !== undefined && contract?.total_amount !== null
      ? String(contract.total_amount)
      : '',
  )
  const [currency, setCurrency] = useState(contract?.currency || 'IRT')
  const [effectiveFrom, setEffectiveFrom] = useState(contract?.effective_from || '')
  const [effectiveTo, setEffectiveTo] = useState(contract?.effective_to || '')
  const [notes, setNotes] = useState(contract?.notes || '')

  const [saving, setSaving] = useState(false)
  const [formError, setFormError] = useState('')

  useEffect(() => {
    if (mode !== 'create') return undefined
    let alive = true
    if (proposalId) {
      api.get(`/commercial/proposals/${proposalId}/`)
        .then(({ data }) => {
          if (!alive) return
          setFixedProposal(data)
          const defaults = proposalDefaults(data)
          setTotalAmount(defaults.totalAmount)
          setCurrency(defaults.currency)
          setLoading(false)
        })
        .catch(() => {
          if (!alive) return
          setLoading(false)
          setFormError('خطا در دریافت اطلاعات پیشنهاد.')
        })
      return () => { alive = false }
    }
    Promise.all([
      fetchAll('/commercial/proposals/', { status: 'accepted' }),
      fetchAll('/commercial/contracts/'),
    ])
      .then(([proposals, contracts]) => {
        if (!alive) return
        const linked = new Set(contracts.map((row) => row.proposal).filter(Boolean))
        setProposalOptions(proposals.filter((row) => !linked.has(row.id)))
        setLoading(false)
      })
      .catch(() => {
        if (alive) setLoading(false)
      })
    return () => { alive = false }
  }, [mode, proposalId])

  const selectedProposal = fixedProposal
    || proposalOptions.find((row) => String(row.id) === selectedId)
    || null

  function handleSelectProposal(value) {
    setSelectedId(value)
    const picked = proposalOptions.find((row) => String(row.id) === value)
    if (picked) {
      const defaults = proposalDefaults(picked)
      setTotalAmount(defaults.totalAmount)
      setCurrency(defaults.currency)
    }
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setFormError('')
    if (mode === 'create' && !selectedId) {
      setFormError('انتخاب پیشنهاد پذیرفته‌شده الزامی است.')
      return
    }
    if (effectiveFrom && effectiveTo && effectiveTo < effectiveFrom) {
      setFormError('تاریخ پایان اعتبار نباید پیش از تاریخ شروع باشد.')
      return
    }
    const amountText = String(totalAmount ?? '').trim()
    if (amountText !== '' && Number.isNaN(Number(amountText))) {
      setFormError('مبلغ کل باید یک عدد معتبر باشد.')
      return
    }
    if (amountText !== '' && Number(amountText) < 0) {
      setFormError('مبلغ نباید منفی باشد.')
      return
    }
    setSaving(true)
    try {
      let response
      if (mode === 'create') {
        const payload = {
          proposal: Number(selectedId),
          currency,
          effective_from: effectiveFrom || null,
          effective_to: effectiveTo || null,
          notes,
        }
        if (amountText !== '') payload.total_amount = amountText
        response = await api.post('/commercial/contracts/', payload)
      } else {
        response = await api.patch(`/commercial/contracts/${contract.id}/`, {
          total_amount: amountText === '' ? '0' : amountText,
          currency,
          effective_from: effectiveFrom || null,
          effective_to: effectiveTo || null,
          notes,
        })
      }
      onSaved?.(response.data)
    } catch (err) {
      setFormError(flattenErrors(err))
    } finally {
      setSaving(false)
    }
  }

  return (
    <Modal
      title={mode === 'create' ? 'قرارداد جدید' : 'ویرایش قرارداد'}
      subtitle={
        mode === 'create'
          ? 'قرارداد از پیشنهاد پذیرفته‌شده ایجاد می‌شود و شماره آن خودکار تعیین می‌گردد.'
          : `${contract?.contract_number || ''} — ویرایش فقط در وضعیت پیش‌نویس یا فعال مجاز است.`
      }
      onClose={onClose}
      size="md"
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        {mode === 'create' && (
          <div>
            <label className="block text-xs mb-1" style={{ color: 'var(--text-muted)' }}>
              پیشنهاد پذیرفته‌شده *
            </label>
            {proposalId ? (
              <div
                className="rounded-lg px-3 py-2.5 text-sm"
                style={{ background: 'var(--surface-alt)', border: '1px solid var(--border)', color: 'var(--text)' }}
              >
                {fixedProposal
                  ? `${proposalCode(fixedProposal)} — ${proposalTitle(fixedProposal)}`
                  : 'در حال بارگذاری...'}
                {fixedProposal?.current_version_detail && (
                  <div className="text-[11px] mt-1" style={{ color: 'var(--text-muted)' }}>
                    مبلغ نسخه پذیرفته‌شده:{' '}
                    {formatMoneyValue(
                      fixedProposal.current_version_detail.total_amount,
                      fixedProposal.current_version_detail.currency,
                      fixedProposal.current_version_detail.currency_display,
                    )}
                  </div>
                )}
              </div>
            ) : (
              <select
                className="ui-input"
                style={INPUT_STYLE}
                value={selectedId}
                onChange={(event) => handleSelectProposal(event.target.value)}
                disabled={loading}
                required
              >
                <option value="">
                  {loading ? 'در حال بارگذاری...' : 'انتخاب پیشنهاد پذیرفته‌شده'}
                </option>
                {proposalOptions.map((row) => (
                  <option key={row.id} value={String(row.id)}>
                    {proposalCode(row)} — {proposalTitle(row)}
                  </option>
                ))}
              </select>
            )}
            {!loading && !proposalId && proposalOptions.length === 0 && (
              <p className="text-[11px] mt-1" style={{ color: 'var(--text-muted)' }}>
                هیچ پیشنهاد پذیرفته‌شده بدون قراردادی وجود ندارد. ابتدا یک پیشنهاد را تأیید کنید.
              </p>
            )}
          </div>
        )}

        {selectedProposal?.current_version_detail && !fixedProposal && (
          <div className="text-xs rounded-lg p-2.5" style={{ background: 'var(--surface-alt)', color: 'var(--text-muted)' }}>
            مبلغ نسخه پذیرفته‌شده:{' '}
            <span className="font-bold" style={{ color: 'var(--text)' }}>
              {formatMoneyValue(
                selectedProposal.current_version_detail.total_amount,
                selectedProposal.current_version_detail.currency,
                selectedProposal.current_version_detail.currency_display,
              )}
            </span>
          </div>
        )}

        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          <div>
            <label className="block text-xs mb-1" style={{ color: 'var(--text-muted)' }}>
              مبلغ قرارداد
            </label>
            <input
              type="text"
              inputMode="decimal"
              dir="ltr"
              className="ui-input text-left"
              style={INPUT_STYLE}
              value={totalAmount}
              onChange={(event) => setTotalAmount(event.target.value)}
              placeholder="خالی = مبلغ پیشنهاد پذیرفته‌شده"
            />
          </div>
          <div>
            <label className="block text-xs mb-1" style={{ color: 'var(--text-muted)' }}>
              ارز
            </label>
            <select
              className="ui-input"
              style={INPUT_STYLE}
              value={currency}
              onChange={(event) => setCurrency(event.target.value)}
            >
              {CURRENCY_OPTIONS.map((code) => (
                <option key={code} value={code}>{CURRENCY_LABELS[code] || code} ({code})</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs mb-1" style={{ color: 'var(--text-muted)' }}>
              شروع اعتبار
            </label>
            <input
              type="date"
              dir="ltr"
              className="ui-input text-left"
              style={INPUT_STYLE}
              value={effectiveFrom}
              onChange={(event) => setEffectiveFrom(event.target.value)}
            />
          </div>
          <div>
            <label className="block text-xs mb-1" style={{ color: 'var(--text-muted)' }}>
              پایان اعتبار
            </label>
            <input
              type="date"
              dir="ltr"
              className="ui-input text-left"
              style={INPUT_STYLE}
              value={effectiveTo}
              onChange={(event) => setEffectiveTo(event.target.value)}
            />
          </div>
        </div>

        <div>
          <label className="block text-xs mb-1" style={{ color: 'var(--text-muted)' }}>
            یادداشت‌ها
          </label>
          <textarea
            rows={3}
            className="ui-input"
            style={INPUT_STYLE}
            value={notes}
            onChange={(event) => setNotes(event.target.value)}
            placeholder="توضیحات و مفروضات قرارداد..."
          />
        </div>

        {formError && (
          <div className="rounded-lg p-3 text-xs" style={{ background: 'var(--danger-soft)', color: 'var(--danger)' }} role="alert">
            {formError}
          </div>
        )}

        <div className="flex justify-end gap-2 pt-1">
          <button type="button" onClick={onClose} disabled={saving} className="ui-btn ui-btn-ghost">
            انصراف
          </button>
          <button
            type="submit"
            disabled={saving || (mode === 'create' && (loading || (!proposalId && proposalOptions.length === 0)))}
            className="ui-btn ui-btn-primary"
          >
            <Save size={15} aria-hidden="true" />
            {saving ? 'در حال ذخیره...' : mode === 'create' ? 'ایجاد قرارداد' : 'ذخیره تغییرات'}
          </button>
        </div>
      </form>
    </Modal>
  )
}
