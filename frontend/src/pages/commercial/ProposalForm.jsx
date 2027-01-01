import { useEffect, useState } from 'react'
import { Plus, Save, Trash2 } from 'lucide-react'
import api from '../../api/client'
import { fetchAll } from '../../lib/fetchAll'
import Modal from '../../components/engineering/Modal'
import {
  ANCHOR_FIELDS,
  ANCHOR_LABELS,
  CURRENCY_LABELS,
  CURRENCY_OPTIONS,
  blankLineItem,
  flattenErrors,
  lineItemsToRows,
  numericValue,
  proposalCode,
  rowsToLineItems,
  sumLineItemTotals,
} from '../../lib/commercial'

const INPUT_STYLE = {
  background: 'var(--surface-alt)',
  color: 'var(--text)',
  border: '1px solid var(--border)',
}

function anchorStateFrom(anchor) {
  for (const field of ANCHOR_FIELDS) {
    const value = anchor?.[field]
    if (value !== undefined && value !== null && value !== '') {
      return { type: field, id: String(value) }
    }
  }
  return { type: 'inquiry', id: '' }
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

export default function ProposalForm({
  mode = 'create',
  initialAnchor = {},
  proposal = null,
  onClose,
  onSaved,
}) {
  const source = mode === 'version' ? proposal?.current_version_detail : null
  const anchorInitial = anchorStateFrom(initialAnchor)

  const [anchorType, setAnchorType] = useState(anchorInitial.type)
  const [anchorId, setAnchorId] = useState(anchorInitial.id)
  const [refs, setRefs] = useState({ inquiries: [], leads: [], projects: [] })
  const [refsLoading, setRefsLoading] = useState(mode === 'create')

  const [title, setTitle] = useState(source?.title || '')
  const [scopeSummary, setScopeSummary] = useState(source?.scope_summary || '')
  const [paymentTerms, setPaymentTerms] = useState(source?.payment_terms || '')
  const [validUntil, setValidUntil] = useState(source?.valid_until || '')
  const [currency, setCurrency] = useState(source?.currency || 'IRT')
  const [totalAmount, setTotalAmount] = useState(
    source?.total_amount !== undefined && source?.total_amount !== null
      ? String(source.total_amount)
      : '',
  )
  const [rows, setRows] = useState(() => lineItemsToRows(source?.line_items))

  const [saving, setSaving] = useState(false)
  const [formError, setFormError] = useState('')

  useEffect(() => {
    if (mode !== 'create') return undefined
    let alive = true
    Promise.all([
      fetchAll('/crm/inquiries/').catch(() => []),
      fetchAll('/crm/leads/').catch(() => []),
      fetchAll('/projects/').catch(() => []),
    ]).then(([inquiries, leads, projects]) => {
      if (!alive) return
      setRefs({ inquiries, leads, projects })
      setRefsLoading(false)
    })
    return () => { alive = false }
  }, [mode])

  const anchorOptions = anchorType === 'inquiry'
    ? refs.inquiries
    : anchorType === 'lead'
      ? refs.leads
      : refs.projects

  function updateRow(index, field, value) {
    const next = rows.map((row, i) => (i === index ? { ...row, [field]: value } : row))
    const updated = next[index]
    if (field === 'quantity' || field === 'unit_price') {
      const qty = numericValue(updated.quantity)
      const price = numericValue(updated.unit_price)
      if (qty !== null && price !== null) {
        updated.total = String(Math.round(qty * price * 100) / 100)
      }
    }
    setRows(next)
    const sum = sumLineItemTotals(next)
    if (sum > 0) setTotalAmount(String(Math.round(sum * 100) / 100))
  }

  function addRow() {
    setRows([...rows, blankLineItem()])
  }

  function removeRow(index) {
    const next = rows.filter((_, i) => i !== index)
    setRows(next.length ? next : [blankLineItem()])
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setFormError('')
    const trimmedTitle = title.trim()
    if (!trimmedTitle) {
      setFormError('عنوان نسخه پیشنهاد الزامی است.')
      return
    }
    if (mode === 'create' && !anchorId) {
      setFormError('انتخاب لنگر (درخواست، سرنخ یا پروژه) الزامی است.')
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
    const payload = {
      title: trimmedTitle,
      scope_summary: scopeSummary,
      line_items: rowsToLineItems(rows),
      total_amount: amountText === '' ? '0' : amountText,
      currency,
      payment_terms: paymentTerms,
      valid_until: validUntil || null,
    }
    setSaving(true)
    try {
      let response
      if (mode === 'create') {
        response = await api.post('/commercial/proposals/', {
          ...payload,
          anchor_type: anchorType,
          anchor_id: anchorId,
        })
      } else {
        response = await api.post(
          `/commercial/proposals/${proposal.id}/versions/`,
          payload,
        )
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
      title={mode === 'create' ? 'پیشنهاد تجاری جدید' : 'افزودن نسخه جدید'}
      subtitle={
        mode === 'create'
          ? 'پیشنهاد به حداقل یکی از درخواست، سرنخ یا پروژه متصل می‌شود.'
          : `پیشنهاد ${proposalCode(proposal)} — نسخه جدید در وضعیت پیش‌نویس ثبت می‌شود.`
      }
      onClose={onClose}
      size="lg"
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        {mode === 'create' && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs mb-1" style={{ color: 'var(--text-muted)' }}>
                نوع لنگر *
              </label>
              <select
                className="ui-input"
                style={INPUT_STYLE}
                value={anchorType}
                onChange={(event) => {
                  setAnchorType(event.target.value)
                  setAnchorId('')
                }}
              >
                {ANCHOR_FIELDS.map((field) => (
                  <option key={field} value={field}>{ANCHOR_LABELS[field]}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs mb-1" style={{ color: 'var(--text-muted)' }}>
                {ANCHOR_LABELS[anchorType]} *
              </label>
              <select
                className="ui-input"
                style={INPUT_STYLE}
                value={anchorId}
                onChange={(event) => setAnchorId(event.target.value)}
                required
              >
                <option value="">
                  {refsLoading ? 'در حال بارگذاری...' : `انتخاب ${ANCHOR_LABELS[anchorType]}`}
                </option>
                {anchorOptions.map((item) => (
                  <option key={item.id} value={String(item.id)}>
                    {anchorOptionLabel(item, anchorType)}
                  </option>
                ))}
              </select>
            </div>
          </div>
        )}

        <div>
          <label className="block text-xs mb-1" style={{ color: 'var(--text-muted)' }}>
            عنوان پیشنهاد *
          </label>
          <input
            type="text"
            className="ui-input"
            style={INPUT_STYLE}
            value={title}
            onChange={(event) => setTitle(event.target.value)}
            placeholder="مثلاً پیشنهاد EPC نیروگاه ۱۰ کیلوواتی"
            maxLength={255}
            required
          />
        </div>

        <div>
          <label className="block text-xs mb-1" style={{ color: 'var(--text-muted)' }}>
            خلاصه محدوده
          </label>
          <textarea
            rows={3}
            className="ui-input"
            style={INPUT_STYLE}
            value={scopeSummary}
            onChange={(event) => setScopeSummary(event.target.value)}
            placeholder="شرح محدوده کار، تجهیزات و تعهدات..."
          />
        </div>

        <div>
          <div className="flex items-center justify-between gap-2 mb-1.5">
            <span className="text-xs" style={{ color: 'var(--text-muted)' }}>اقلام پیشنهاد</span>
            <button type="button" onClick={addRow} className="ui-btn ui-btn-ghost min-h-8 py-1 px-2.5 text-xs">
              <Plus size={13} aria-hidden="true" />
              افزودن قلم
            </button>
          </div>
          <div className="space-y-2">
            {rows.map((row, index) => (
              <div key={index} className="grid grid-cols-12 gap-1.5 items-center">
                <input
                  type="text"
                  className="ui-input col-span-12 md:col-span-5 text-xs"
                  style={INPUT_STYLE}
                  value={row.description}
                  onChange={(event) => updateRow(index, 'description', event.target.value)}
                  placeholder="شرح قلم"
                  aria-label={`شرح قلم ${index + 1}`}
                />
                <input
                  type="text"
                  inputMode="decimal"
                  dir="ltr"
                  className="ui-input col-span-4 md:col-span-2 text-xs text-left"
                  style={INPUT_STYLE}
                  value={row.quantity}
                  onChange={(event) => updateRow(index, 'quantity', event.target.value)}
                  placeholder="تعداد"
                  aria-label={`تعداد قلم ${index + 1}`}
                />
                <input
                  type="text"
                  inputMode="decimal"
                  dir="ltr"
                  className="ui-input col-span-4 md:col-span-2 text-xs text-left"
                  style={INPUT_STYLE}
                  value={row.unit_price}
                  onChange={(event) => updateRow(index, 'unit_price', event.target.value)}
                  placeholder="قیمت واحد"
                  aria-label={`قیمت واحد قلم ${index + 1}`}
                />
                <input
                  type="text"
                  inputMode="decimal"
                  dir="ltr"
                  className="ui-input col-span-3 md:col-span-2 text-xs text-left"
                  style={INPUT_STYLE}
                  value={row.total}
                  onChange={(event) => updateRow(index, 'total', event.target.value)}
                  placeholder="جمع"
                  aria-label={`جمع قلم ${index + 1}`}
                />
                <button
                  type="button"
                  onClick={() => removeRow(index)}
                  className="col-span-1 inline-flex items-center justify-center rounded-lg min-h-9"
                  style={{ color: 'var(--danger)' }}
                  title="حذف قلم"
                  aria-label={`حذف قلم ${index + 1}`}
                >
                  <Trash2 size={15} aria-hidden="true" />
                </button>
              </div>
            ))}
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          <div>
            <label className="block text-xs mb-1" style={{ color: 'var(--text-muted)' }}>
              مبلغ کل
            </label>
            <input
              type="text"
              inputMode="decimal"
              dir="ltr"
              className="ui-input text-left"
              style={INPUT_STYLE}
              value={totalAmount}
              onChange={(event) => setTotalAmount(event.target.value)}
              placeholder="0"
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
              اعتبار تا
            </label>
            <input
              type="date"
              dir="ltr"
              className="ui-input text-left"
              style={INPUT_STYLE}
              value={validUntil}
              onChange={(event) => setValidUntil(event.target.value)}
            />
          </div>
        </div>

        <div>
          <label className="block text-xs mb-1" style={{ color: 'var(--text-muted)' }}>
            شرایط پرداخت
          </label>
          <textarea
            rows={2}
            className="ui-input"
            style={INPUT_STYLE}
            value={paymentTerms}
            onChange={(event) => setPaymentTerms(event.target.value)}
            placeholder="مثلاً ۵۰٪ پیش‌پرداخت، ۵۰٪ پس از تحویل"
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
          <button type="submit" disabled={saving} className="ui-btn ui-btn-primary">
            <Save size={15} aria-hidden="true" />
            {saving ? 'در حال ذخیره...' : mode === 'create' ? 'ثبت پیشنهاد' : 'ثبت نسخه'}
          </button>
        </div>
      </form>
    </Modal>
  )
}
