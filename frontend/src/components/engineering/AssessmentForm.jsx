import { useEffect, useState } from 'react'
import { Plus, Save, Trash2 } from 'lucide-react'
import api from '../../api/client'
import { fetchAll } from '../../lib/fetchAll'
import { faNum } from '../../lib/format'
import {
  APPROVER_ROLE_CODES,
  CHECKLIST_STATUS_LABELS,
  DEFAULT_CHECKLIST_ROWS,
  checklistToRows,
  flattenErrors,
  inputsToRows,
  memberLabel,
  rowsToChecklist,
  rowsToInputs,
} from '../../lib/engineering'
import Modal from './Modal'

const INPUT_STYLE = {
  background: 'var(--surface-alt)',
  color: 'var(--text)',
  border: '1px solid var(--border)',
}

function idText(value) {
  return value === null || value === undefined ? '' : String(value)
}

function buildInitialForm(assessment, initialAnchor) {
  if (assessment) {
    return {
      title: assessment.title || '',
      inquiry: idText(assessment.inquiry),
      lead: idText(assessment.lead),
      project: idText(assessment.project),
      site: idText(assessment.site),
      responsible_engineer: idText(assessment.responsible_engineer),
      assigned_approver: idText(assessment.assigned_approver),
      scope_summary: assessment.scope_summary || '',
      capacity_kw_snapshot: assessment.capacity_kw_snapshot === null || assessment.capacity_kw_snapshot === undefined
        ? ''
        : String(assessment.capacity_kw_snapshot),
      assumptions: assessment.assumptions || '',
      checklistRows: checklistToRows(assessment.checklist),
      inputRows: inputsToRows(assessment.inputs),
    }
  }
  const anchor = initialAnchor || {}
  return {
    title: '',
    inquiry: idText(anchor.inquiry),
    lead: idText(anchor.lead),
    project: idText(anchor.project),
    site: idText(anchor.site),
    responsible_engineer: '',
    assigned_approver: '',
    scope_summary: '',
    capacity_kw_snapshot: '',
    assumptions: '',
    checklistRows: DEFAULT_CHECKLIST_ROWS.map((row) => ({ ...row })),
    inputRows: [],
  }
}

function Field({ label, hint, children }) {
  return (
    <label className="block">
      <span className="mb-1 block text-xs font-medium" style={{ color: 'var(--text-muted)' }}>
        {label}
      </span>
      {children}
      {hint && (
        <span className="mt-1 block text-[11px]" style={{ color: 'var(--text-muted)' }}>{hint}</span>
      )}
    </label>
  )
}

function withFallback(options, value, label) {
  if (!value) return options
  if (options.some((item) => String(item.id) === String(value))) return options
  return [{ id: value, __label: label || `#${value}` }, ...options]
}

function inquiryLabel(item) {
  if (item.__label) return item.__label
  const ref = item.reference || `#${item.id}`
  return `${ref} — ${item.title || item.full_name || ''}`.replace(/ — $/, '')
}

function leadLabel(item) {
  if (item.__label) return item.__label
  const code = item.code || `#${item.id}`
  return `${code} — ${item.title || ''}`.replace(/ — $/, '')
}

function projectLabel(item) {
  if (item.__label) return item.__label
  return `${item.code || `#${item.id}`} — ${item.name || ''}`.replace(/ — $/, '')
}

function siteLabel(item) {
  if (item.__label) return item.__label
  return `${item.code || `#${item.id}`} — ${item.name || item.city || item.province || ''}`.replace(/ — $/, '')
}

export default function AssessmentForm({ assessment, initialAnchor, onClose, onSaved }) {
  const [form, setForm] = useState(() => buildInitialForm(assessment, initialAnchor))
  const [refs, setRefs] = useState({ members: [], inquiries: [], leads: [], projects: [], sites: [] })
  const [refsLoading, setRefsLoading] = useState(true)
  const [formError, setFormError] = useState('')
  const [saving, setSaving] = useState(false)

  useEffect(() => {
    let alive = true
    async function loadRefs() {
      const [members, inquiries, leads, projects, sites] = await Promise.all([
        fetchAll('/engineering/members/').catch(() => []),
        fetchAll('/crm/inquiries/').catch(() => []),
        fetchAll('/crm/leads/').catch(() => []),
        fetchAll('/projects/').catch(() => []),
        fetchAll('/sites/').catch(() => []),
      ])
      if (!alive) return
      setRefs({ members, inquiries, leads, projects, sites })
      setRefsLoading(false)
    }
    loadRefs()
    return () => { alive = false }
  }, [])

  function setField(name, value) {
    setForm((previous) => ({ ...previous, [name]: value }))
  }

  function updateChecklistRow(index, field, value) {
    setForm((previous) => ({
      ...previous,
      checklistRows: previous.checklistRows.map((row, rowIndex) => (
        rowIndex === index ? { ...row, [field]: value } : row
      )),
    }))
  }

  function addChecklistRow() {
    setForm((previous) => ({
      ...previous,
      checklistRows: [...previous.checklistRows, { key: '', status: 'unknown', note: '' }],
    }))
  }

  function removeChecklistRow(index) {
    setForm((previous) => ({
      ...previous,
      checklistRows: previous.checklistRows.filter((_, rowIndex) => rowIndex !== index),
    }))
  }

  function updateInputRow(index, field, value) {
    setForm((previous) => ({
      ...previous,
      inputRows: previous.inputRows.map((row, rowIndex) => (
        rowIndex === index ? { ...row, [field]: value } : row
      )),
    }))
  }

  function addInputRow() {
    setForm((previous) => ({
      ...previous,
      inputRows: [...previous.inputRows, { key: '', value: '' }],
    }))
  }

  function removeInputRow(index) {
    setForm((previous) => ({
      ...previous,
      inputRows: previous.inputRows.filter((_, rowIndex) => rowIndex !== index),
    }))
  }

  const approverOptions = (() => {
    const base = refs.members.filter((member) => APPROVER_ROLE_CODES.includes(member.role_code))
    return withFallback(base, form.assigned_approver, assessment?.assigned_approver_name)
  })()

  const responsibleOptions = withFallback(
    refs.members,
    form.responsible_engineer,
    assessment?.responsible_engineer_name,
  )

  const inquiryOptions = withFallback(refs.inquiries, form.inquiry, assessment?.inquiry_label)
  const leadOptions = withFallback(refs.leads, form.lead, assessment?.lead_label)
  const projectOptions = withFallback(refs.projects, form.project, assessment?.project_label)
  const siteOptions = withFallback(refs.sites, form.site, assessment?.site_label)

  async function handleSubmit(event) {
    event.preventDefault()
    setFormError('')

    const title = form.title.trim()
    if (!title) {
      setFormError('عنوان ارزیابی الزامی است.')
      return
    }
    if (!form.inquiry && !form.lead && !form.project) {
      setFormError('ارزیابی باید به حداقل یکی از درخواست، سرنخ یا پروژه متصل باشد.')
      return
    }
    if (!form.responsible_engineer) {
      setFormError('انتخاب مهندس مسئول الزامی است.')
      return
    }
    if (form.assigned_approver && form.assigned_approver === form.responsible_engineer) {
      setFormError('تأییدکننده باید با مهندس مسئول متفاوت باشد.')
      return
    }

    const checklistKeys = []
    for (const row of form.checklistRows) {
      const key = String(row.key || '').trim()
      const hasNote = String(row.note || '').trim() !== ''
      if (!key && hasNote) {
        setFormError('برای هر آیتم چک‌لیست، عنوان الزامی است.')
        return
      }
      if (!key) continue
      if (checklistKeys.includes(key)) {
        setFormError(`عنوان آیتم چک‌لیست تکراری است: ${key}`)
        return
      }
      checklistKeys.push(key)
    }

    const inputKeys = []
    for (const row of form.inputRows) {
      const key = String(row.key || '').trim()
      const hasValue = String(row.value ?? '').trim() !== ''
      if (!key && hasValue) {
        setFormError('برای هر ورودی فنی، نام پارامتر الزامی است.')
        return
      }
      if (!key) continue
      if (inputKeys.includes(key)) {
        setFormError(`نام ورودی فنی تکراری است: ${key}`)
        return
      }
      inputKeys.push(key)
    }

    const payload = {
      title,
      scope_summary: form.scope_summary.trim(),
      capacity_kw_snapshot: form.capacity_kw_snapshot === '' ? null : form.capacity_kw_snapshot,
      inquiry: form.inquiry ? Number(form.inquiry) : null,
      lead: form.lead ? Number(form.lead) : null,
      project: form.project || null,
      site: form.site ? Number(form.site) : null,
      responsible_engineer: form.responsible_engineer ? Number(form.responsible_engineer) : null,
      assigned_approver: form.assigned_approver ? Number(form.assigned_approver) : null,
      assumptions: form.assumptions.trim(),
      checklist: rowsToChecklist(form.checklistRows),
      inputs: rowsToInputs(form.inputRows),
    }

    setSaving(true)
    try {
      const response = assessment
        ? await api.patch(`/engineering/assessments/${assessment.id}/`, payload)
        : await api.post('/engineering/assessments/', payload)
      onSaved?.(response.data)
    } catch (err) {
      setFormError(flattenErrors(err, 'خطا در ذخیره ارزیابی مهندسی.'))
    } finally {
      setSaving(false)
    }
  }

  return (
    <Modal
      title={assessment ? 'ویرایش ارزیابی مهندسی' : 'ایجاد ارزیابی مهندسی'}
      subtitle={assessment ? `شناسه ${faNum(assessment.id)}` : 'ثبت ارزیابی انسانی؛ هیچ تصمیم مهندسی به‌صورت خودکار صادر نمی‌شود.'}
      onClose={saving ? () => {} : onClose}
      size="lg"
    >
      <form onSubmit={handleSubmit} className="space-y-5">
        {formError && (
          <div
            className="rounded-xl px-4 py-3 text-sm"
            style={{ background: 'var(--danger-soft)', color: 'var(--danger)' }}
            role="alert"
          >
            {formError}
          </div>
        )}

        <section className="space-y-3">
          <h3 className="text-sm font-bold" style={{ color: 'var(--text)' }}>اطلاعات پایه</h3>
          <Field label="عنوان ارزیابی *">
            <input
              type="text"
              className="ui-input"
              value={form.title}
              onChange={(event) => setField('title', event.target.value)}
              placeholder="مثلاً ارزیابی فنی ۱۰ کیلووات سقف کارخانه"
              required
            />
          </Field>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div className="sm:col-span-2">
              <Field label="خلاصه محدوده ارزیابی">
                <textarea
                  rows={2}
                  className="ui-input"
                  style={INPUT_STYLE}
                  value={form.scope_summary}
                  onChange={(event) => setField('scope_summary', event.target.value)}
                  placeholder="محدوده، محدودیت‌ها و هدف ارزیابی"
                />
              </Field>
            </div>
            <Field label="ظرفیت (کیلووات)" hint="اختیاری — تصویر لحظه‌ای از ظرفیت">
              <input
                type="number"
                min="0"
                step="0.01"
                dir="ltr"
                className="ui-input"
                value={form.capacity_kw_snapshot}
                onChange={(event) => setField('capacity_kw_snapshot', event.target.value)}
                placeholder="مثلاً 100"
              />
            </Field>
          </div>
        </section>

        <section className="space-y-3">
          <div>
            <h3 className="text-sm font-bold" style={{ color: 'var(--text)' }}>اتصال به موجودیت‌ها</h3>
            <p className="text-[11px] mt-1" style={{ color: 'var(--text-muted)' }}>
              حداقل یکی از درخواست، سرنخ یا پروژه الزامی است. اتصال به سایت اختیاری است.
            </p>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <Field label="درخواست عمومی">
              <select
                className="ui-input"
                value={form.inquiry}
                onChange={(event) => setField('inquiry', event.target.value)}
              >
                <option value="">بدون اتصال</option>
                {inquiryOptions.map((item) => (
                  <option key={`inquiry-${item.id}`} value={String(item.id)}>{inquiryLabel(item)}</option>
                ))}
              </select>
            </Field>
            <Field label="سرنخ">
              <select
                className="ui-input"
                value={form.lead}
                onChange={(event) => setField('lead', event.target.value)}
              >
                <option value="">بدون اتصال</option>
                {leadOptions.map((item) => (
                  <option key={`lead-${item.id}`} value={String(item.id)}>{leadLabel(item)}</option>
                ))}
              </select>
            </Field>
            <Field label="پروژه">
              <select
                className="ui-input"
                value={form.project}
                onChange={(event) => setField('project', event.target.value)}
              >
                <option value="">بدون اتصال</option>
                {projectOptions.map((item) => (
                  <option key={`project-${item.id}`} value={String(item.id)}>{projectLabel(item)}</option>
                ))}
              </select>
            </Field>
            <Field label="سایت">
              <select
                className="ui-input"
                value={form.site}
                onChange={(event) => setField('site', event.target.value)}
              >
                <option value="">بدون اتصال</option>
                {siteOptions.map((item) => (
                  <option key={`site-${item.id}`} value={String(item.id)}>{siteLabel(item)}</option>
                ))}
              </select>
            </Field>
          </div>
          {refsLoading && (
            <p className="text-[11px]" style={{ color: 'var(--text-muted)' }}>
              در حال بارگذاری فهرست‌های قابل دسترس...
            </p>
          )}
        </section>

        <section className="space-y-3">
          <h3 className="text-sm font-bold" style={{ color: 'var(--text)' }}>مسئولیت‌ها</h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <Field label="مهندس مسئول *">
              <select
                className="ui-input"
                value={form.responsible_engineer}
                onChange={(event) => setField('responsible_engineer', event.target.value)}
                required
              >
                <option value="">انتخاب کنید</option>
                {responsibleOptions.map((member) => (
                  <option key={`resp-${member.id}`} value={String(member.id)}>
                    {member.__label || memberLabel(member)}
                  </option>
                ))}
              </select>
            </Field>
            <Field
              label="تأییدکننده گزارش"
              hint="فقط نقش‌های CTO، مدیر طرح یا PMO؛ برای ارسال گزارش الزامی است و باید با مهندس مسئول متفاوت باشد."
            >
              <select
                className="ui-input"
                value={form.assigned_approver}
                onChange={(event) => setField('assigned_approver', event.target.value)}
              >
                <option value="">بدون تأییدکننده</option>
                {approverOptions.map((member) => (
                  <option key={`appr-${member.id}`} value={String(member.id)}>
                    {member.__label || memberLabel(member)}
                  </option>
                ))}
              </select>
            </Field>
          </div>
        </section>

        <section className="space-y-2">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="text-sm font-bold" style={{ color: 'var(--text)' }}>چک‌لیست فنی</h3>
              <p className="text-[11px] mt-0.5" style={{ color: 'var(--text-muted)' }}>
                وضعیت هر آیتم را ثبت کنید؛ این چک‌لیست در نسخه‌های گزارش به‌صورت تصویر لحظه‌ای ذخیره می‌شود.
              </p>
            </div>
            <button type="button" onClick={addChecklistRow} className="ui-btn ui-btn-ghost min-h-9 py-1 text-xs">
              <Plus size={14} aria-hidden="true" />
              افزودن آیتم
            </button>
          </div>
          {form.checklistRows.length === 0 ? (
            <p className="text-xs rounded-lg px-3 py-2" style={{ background: 'var(--surface-alt)', color: 'var(--text-muted)' }}>
              آیتمی ثبت نشده است.
            </p>
          ) : (
            <div className="space-y-2">
              {form.checklistRows.map((row, index) => (
                <div key={`check-${index}`} className="grid grid-cols-1 sm:grid-cols-12 gap-2 items-start">
                  <input
                    type="text"
                    className="ui-input sm:col-span-4"
                    value={row.key}
                    onChange={(event) => updateChecklistRow(index, 'key', event.target.value)}
                    placeholder="عنوان آیتم"
                    aria-label="عنوان آیتم چک‌لیست"
                  />
                  <select
                    className="ui-input sm:col-span-3"
                    value={row.status}
                    onChange={(event) => updateChecklistRow(index, 'status', event.target.value)}
                    aria-label="وضعیت آیتم چک‌لیست"
                  >
                    {Object.entries(CHECKLIST_STATUS_LABELS).map(([value, label]) => (
                      <option key={value} value={value}>{label}</option>
                    ))}
                  </select>
                  <input
                    type="text"
                    className="ui-input sm:col-span-4"
                    value={row.note}
                    onChange={(event) => updateChecklistRow(index, 'note', event.target.value)}
                    placeholder="یادداشت (اختیاری)"
                    aria-label="یادداشت آیتم چک‌لیست"
                  />
                  <button
                    type="button"
                    onClick={() => removeChecklistRow(index)}
                    className="w-11 h-11 rounded-lg inline-flex items-center justify-center cursor-pointer hover:bg-[var(--danger-soft)] sm:col-span-1"
                    style={{ color: 'var(--danger)' }}
                    aria-label="حذف آیتم چک‌لیست"
                    title="حذف آیتم"
                  >
                    <Trash2 size={16} aria-hidden="true" />
                  </button>
                </div>
              ))}
            </div>
          )}
        </section>

        <section className="space-y-2">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="text-sm font-bold" style={{ color: 'var(--text)' }}>ورودی‌های فنی</h3>
              <p className="text-[11px] mt-0.5" style={{ color: 'var(--text-muted)' }}>
                جفت‌های نام و مقدار (مثلاً مساحت سقف، شیب، فاصله از شبکه). مقادیر عددی به‌صورت عدد ذخیره می‌شوند.
              </p>
            </div>
            <button type="button" onClick={addInputRow} className="ui-btn ui-btn-ghost min-h-9 py-1 text-xs">
              <Plus size={14} aria-hidden="true" />
              افزودن ورودی
            </button>
          </div>
          {form.inputRows.length === 0 ? (
            <p className="text-xs rounded-lg px-3 py-2" style={{ background: 'var(--surface-alt)', color: 'var(--text-muted)' }}>
              ورودی فنی ثبت نشده است.
            </p>
          ) : (
            <div className="space-y-2">
              {form.inputRows.map((row, index) => (
                <div key={`input-${index}`} className="grid grid-cols-1 sm:grid-cols-12 gap-2 items-start">
                  <input
                    type="text"
                    className="ui-input sm:col-span-5"
                    value={row.key}
                    onChange={(event) => updateInputRow(index, 'key', event.target.value)}
                    placeholder="نام پارامتر (مثلاً area_m2)"
                    aria-label="نام ورودی فنی"
                  />
                  <input
                    type="text"
                    className="ui-input sm:col-span-6"
                    value={row.value}
                    onChange={(event) => updateInputRow(index, 'value', event.target.value)}
                    placeholder="مقدار"
                    aria-label="مقدار ورودی فنی"
                  />
                  <button
                    type="button"
                    onClick={() => removeInputRow(index)}
                    className="w-11 h-11 rounded-lg inline-flex items-center justify-center cursor-pointer hover:bg-[var(--danger-soft)] sm:col-span-1"
                    style={{ color: 'var(--danger)' }}
                    aria-label="حذف ورودی فنی"
                    title="حذف ورودی"
                  >
                    <Trash2 size={16} aria-hidden="true" />
                  </button>
                </div>
              ))}
            </div>
          )}
        </section>

        <section className="space-y-3">
          <Field label="فرضیات">
            <textarea
              rows={3}
              className="ui-input"
              style={INPUT_STYLE}
              value={form.assumptions}
              onChange={(event) => setField('assumptions', event.target.value)}
              placeholder="فرضیات مهندسی که مبنای گزارش هستند"
            />
          </Field>
        </section>

        <div className="flex flex-wrap items-center justify-end gap-2 pt-2" style={{ borderTop: '1px solid var(--border)' }}>
          <button type="button" onClick={onClose} disabled={saving} className="ui-btn ui-btn-ghost">
            انصراف
          </button>
          <button type="submit" disabled={saving} className="ui-btn ui-btn-primary">
            <Save size={16} aria-hidden="true" />
            {saving ? 'در حال ذخیره...' : assessment ? 'ذخیره تغییرات' : 'ثبت ارزیابی'}
          </button>
        </div>
      </form>
    </Modal>
  )
}
