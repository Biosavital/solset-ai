import { useState } from 'react'
import axios from 'axios'

const PROVINCES = [
  'آذربایجان شرقی', 'آذربایجان غربی', 'اردبیل', 'اصفهان', 'البرز', 'ایلام',
  'بوشهر', 'تهران', 'چهارمحال و بختیاری', 'خراسان جنوبی', 'خراسان رضوی',
  'خراسان شمالی', 'خوزستان', 'زنجان', 'سمنان', 'سیستان و بلوچستان', 'فارس',
  'قزوین', 'قم', 'کردستان', 'کرمان', 'کرمانشاه', 'کهگیلویه و بویراحمد',
  'گلستان', 'گیلان', 'لرستان', 'مازندران', 'مرکزی', 'هرمزگان', 'همدان', 'یزد',
]

const STEPS = [
  { id: 1, title: 'اطلاعات تماس' },
  { id: 2, title: 'درخواست و ظرفیت' },
  { id: 3, title: 'مشخصات فنی' },
  { id: 4, title: 'بازبینی و تأیید' },
]

const INSTALLATION_TYPES = [
  { value: 'ground', label: 'زمینی' },
  { value: 'roof', label: 'پشت‌بام' },
  { value: 'other', label: 'سایر' },
]

const CONTRACT_TYPES = [
  { value: 'epc', label: 'EPC' },
  { value: 'epc_f', label: 'EPC-F' },
  { value: 'turnkey', label: 'Turnkey' },
]

const FINANCING_TYPES = [
  { value: 'self', label: 'خودتأمین' },
  { value: 'crowd', label: 'جمع‌سپاری' },
  { value: 'loan', label: 'تسهیلات' },
  { value: 'other', label: 'سایر' },
]

const INPUT_CLASS = 'w-full rounded-xl px-3 py-2.5 text-sm outline-none transition'
const INPUT_STYLE = { background: 'var(--surface-2)', border: '1px solid var(--border)', color: 'var(--text)' }

function emptySite() {
  return {
    name: '',
    province: '',
    city: '',
    unit_count: '1',
    capacity_per_unit_kw: '',
    installation_type: '',
  }
}

function emptyDistribution() {
  return { province: '', unit_count: '' }
}

function emptyForm() {
  return {
    full_name: '',
    email: '',
    phone: '',
    company: '',
    title: '',
    description: '',
    intake_mode: 'aggregate',
    capacity_per_unit_kw: '',
    unit_count: '',
    total_capacity_kw: '',
    site_count: '',
    province: '',
    city: '',
    province_distribution: [emptyDistribution()],
    sites: [emptySite()],
    installation_type: 'ground',
    contract_type: 'epc',
    financing_type: 'self',
    consent_given: false,
  }
}

function toNumber(value) {
  if (value === '' || value === null || value === undefined) return NaN
  return Number(value)
}

function aggregateTotal(form) {
  const per = toNumber(form.capacity_per_unit_kw)
  const count = toNumber(form.unit_count)
  if (!Number.isFinite(per) || !Number.isFinite(count) || per <= 0 || count <= 0) {
    return ''
  }
  return (per * count).toFixed(2)
}

function detailedTotal(sites) {
  return sites.reduce((sum, site) => {
    const per = toNumber(site.capacity_per_unit_kw)
    const count = toNumber(site.unit_count)
    if (!Number.isFinite(per) || !Number.isFinite(count) || per <= 0 || count <= 0) {
      return sum
    }
    return sum + per * count
  }, 0)
}

function flattenErrors(data) {
  if (!data) return ''
  if (typeof data === 'string') return data
  if (Array.isArray(data)) return data.map(flattenErrors).filter(Boolean).join(' ')
  if (typeof data === 'object') {
    return Object.values(data).map(flattenErrors).filter(Boolean).join(' ')
  }
  return ''
}

function Field({ label, hint, children }) {
  return (
    <label className="block">
      <span className="block text-xs font-medium mb-1.5" style={{ color: 'var(--text)' }}>
        {label}
      </span>
      {children}
      {hint && (
        <span className="block text-[11px] mt-1" style={{ color: 'var(--text-muted)' }}>
          {hint}
        </span>
      )}
    </label>
  )
}

function SummaryRow({ label, value }) {
  return (
    <div className="flex items-start justify-between gap-4 py-2 text-sm" style={{ borderBottom: '1px solid var(--border)' }}>
      <span style={{ color: 'var(--text-muted)' }}>{label}</span>
      <span className="font-medium text-left" style={{ color: 'var(--text)' }}>{value || '—'}</span>
    </div>
  )
}

export default function InquiryPage() {
  const [form, setForm] = useState(emptyForm)
  const [step, setStep] = useState(1)
  const [formError, setFormError] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [success, setSuccess] = useState(null)

  function updateField(name, value) {
    setFormError('')
    setForm((prev) => ({ ...prev, [name]: value }))
  }

  function updateSite(index, name, value) {
    setFormError('')
    setForm((prev) => ({
      ...prev,
      sites: prev.sites.map((site, i) => (i === index ? { ...site, [name]: value } : site)),
    }))
  }

  function addSite() {
    setFormError('')
    setForm((prev) => {
      if (prev.sites.length >= 100) return prev
      return { ...prev, sites: [...prev.sites, emptySite()] }
    })
  }

  function removeSite(index) {
    setFormError('')
    setForm((prev) => {
      if (prev.sites.length === 1) return prev
      return { ...prev, sites: prev.sites.filter((_, i) => i !== index) }
    })
  }

  function updateDistribution(index, name, value) {
    setFormError('')
    setForm((prev) => ({
      ...prev,
      province_distribution: prev.province_distribution.map(
        (row, i) => (i === index ? { ...row, [name]: value } : row),
      ),
    }))
  }

  function addDistribution() {
    setFormError('')
    setForm((prev) => ({
      ...prev,
      province_distribution: [...prev.province_distribution, emptyDistribution()],
    }))
  }

  function removeDistribution(index) {
    setFormError('')
    setForm((prev) => {
      if (prev.province_distribution.length === 1) {
        return { ...prev, province_distribution: [emptyDistribution()] }
      }
      return {
        ...prev,
        province_distribution: prev.province_distribution.filter((_, i) => i !== index),
      }
    })
  }

  function activeDistributionRows() {
    return form.province_distribution.filter(
      (row) => row.province.trim() !== '' || String(row.unit_count).trim() !== '',
    )
  }

  function validateStep(currentStep) {
    if (currentStep === 1) {
      if (!form.full_name.trim() || !form.email.trim() || !form.phone.trim()) {
        return 'نام کامل، ایمیل و شماره تماس الزامی است.'
      }
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email.trim())) {
        return 'ایمیل واردشده معتبر نیست.'
      }
      return ''
    }

    if (currentStep === 2) {
      if (!form.title.trim()) return 'عنوان درخواست الزامی است.'

      if (form.intake_mode === 'aggregate') {
        const per = toNumber(form.capacity_per_unit_kw)
        const units = toNumber(form.unit_count)
        const sitesCount = toNumber(form.site_count)
        if (!Number.isFinite(per) || per <= 0) return 'ظرفیت هر واحد باید عددی بزرگ‌تر از صفر باشد.'
        if (!Number.isInteger(units) || units < 1) return 'تعداد واحد باید عدد صحیح مثبت باشد.'
        if (!Number.isInteger(sitesCount) || sitesCount < 1) return 'تعداد سایت باید عدد صحیح مثبت باشد.'

        const rows = activeDistributionRows()
        if (rows.some((row) => !row.province.trim() || !Number.isInteger(Number(row.unit_count)) || Number(row.unit_count) < 1)) {
          return 'در پراکندگی استانی، استان و تعداد واحد هر ردیف را کامل کنید.'
        }
        if (rows.length > 0) {
          const totalUnits = rows.reduce((sum, row) => sum + Number(row.unit_count), 0)
          if (totalUnits !== units) {
            return 'مجموع تعداد واحد استان‌ها باید برابر تعداد کل واحد باشد.'
          }
          const uniqueProvinces = new Set(rows.map((row) => row.province.trim())).size
          if (sitesCount < uniqueProvinces) {
            return 'تعداد سایت نمی‌تواند کمتر از تعداد استان‌های دارای واحد باشد.'
          }
        } else if (!form.province.trim()) {
          return 'استان یا پراکندگی استانی را مشخص کنید.'
        }
        return ''
      }

      if (form.sites.length < 1) return 'حداقل یک سایت لازم است.'
      if (form.sites.length > 100) return 'حداکثر ۱۰۰ سایت مجاز است.'
      let totalUnits = 0
      let totalCapacity = 0
      for (let i = 0; i < form.sites.length; i += 1) {
        const site = form.sites[i]
        const units = toNumber(site.unit_count)
        const per = toNumber(site.capacity_per_unit_kw)
        if (!site.province || !site.city.trim()) {
          return `استان و شهر سایت ${i + 1} الزامی است.`
        }
        if (!Number.isInteger(units) || units < 1) {
          return `تعداد واحد سایت ${i + 1} باید عدد صحیح مثبت باشد.`
        }
        if (!Number.isFinite(per) || per <= 0) {
          return `ظرفیت هر واحد سایت ${i + 1} باید عددی بزرگ‌تر از صفر باشد.`
        }
        totalUnits += units
        totalCapacity += per * units
      }
      if (totalUnits > 1000000) return 'مجموع تعداد واحد بیش از حد مجاز است.'
      if (totalCapacity > 10000000) return 'مجموع ظرفیت بیش از حد مجاز است.'
      return ''
    }

    if (currentStep === 4) {
      if (!form.consent_given) return 'برای ثبت درخواست، تأیید رضایت‌نامه الزامی است.'
      return ''
    }

    return ''
  }

  function goNext() {
    const error = validateStep(step)
    if (error) {
      setFormError(error)
      return
    }
    setFormError('')
    setStep((prev) => Math.min(4, prev + 1))
  }

  function goBack() {
    setFormError('')
    setStep((prev) => Math.max(1, prev - 1))
  }

  function buildPayload() {
    const base = {
      full_name: form.full_name.trim(),
      email: form.email.trim(),
      phone: form.phone.trim(),
      company: form.company.trim(),
      title: form.title.trim(),
      description: form.description.trim(),
      intake_mode: form.intake_mode,
      installation_type: form.installation_type,
      contract_type: form.contract_type,
      financing_type: form.financing_type,
      consent_given: true,
    }

    if (form.intake_mode === 'aggregate') {
      const rows = activeDistributionRows()
      const distribution = {}
      rows.forEach((row) => {
        const province = row.province.trim()
        distribution[province] = (distribution[province] || 0) + Number(row.unit_count)
      })
      return {
        ...base,
        capacity_per_unit_kw: toNumber(form.capacity_per_unit_kw).toFixed(2),
        unit_count: Number(form.unit_count),
        total_capacity_kw: aggregateTotal(form),
        site_count: Number(form.site_count),
        province: form.province.trim(),
        city: form.city.trim(),
        ...(rows.length > 0 ? { province_distribution: distribution } : {}),
      }
    }

    return {
      ...base,
      sites: form.sites.map((site) => ({
        name: site.name.trim(),
        province: site.province,
        city: site.city.trim(),
        unit_count: Number(site.unit_count),
        capacity_per_unit_kw: toNumber(site.capacity_per_unit_kw).toFixed(2),
        installation_type: site.installation_type || '',
      })),
    }
  }

  async function handleSubmit(event) {
    event.preventDefault()
    const error = validateStep(4)
    if (error) {
      setFormError(error)
      return
    }
    setSubmitting(true)
    setFormError('')
    try {
      const response = await axios.post('/api/public/inquiries/', buildPayload())
      setSuccess(response.data)
      setForm(emptyForm())
      setStep(1)
    } catch (err) {
      if (err.response?.status === 429) {
        setFormError('تعداد درخواست‌ها از این نشانی زیاد بوده است. لطفاً کمی بعد دوباره تلاش کنید.')
      } else {
        const message = err.response?.data?.detail
          || flattenErrors(err.response?.data)
          || 'ثبت درخواست انجام نشد. لطفاً دوباره تلاش کنید.'
        setFormError(message)
      }
    } finally {
      setSubmitting(false)
    }
  }

  const aggregatePreview = aggregateTotal(form)
  const detailedPreview = detailedTotal(form.sites)
  const installationLabel = INSTALLATION_TYPES.find((item) => item.value === form.installation_type)?.label
  const contractLabel = CONTRACT_TYPES.find((item) => item.value === form.contract_type)?.label
  const financingLabel = FINANCING_TYPES.find((item) => item.value === form.financing_type)?.label

  if (success) {
    return (
      <div dir="rtl" className="min-h-screen flex items-center justify-center p-4 sm:p-6" style={{ background: 'var(--surface-alt)' }}>
        <div className="w-full max-w-xl rounded-3xl p-8 text-center" style={{ background: 'var(--surface)', border: '1px solid var(--border)', boxShadow: 'var(--shadow-md)' }}>
          <div className="w-16 h-16 mx-auto rounded-full flex items-center justify-center text-2xl font-bold" style={{ background: 'var(--success-soft)', color: 'var(--success)' }}>
            ✓
          </div>
          <h1 className="text-xl font-extrabold mt-4" style={{ color: 'var(--text)' }}>درخواست شما ثبت شد</h1>
          <p className="text-sm mt-2 leading-7" style={{ color: 'var(--text-muted)' }}>
            تیم فروش در اولین فرصت با شما تماس می‌گیرد. لطفاً کد پیگیری زیر را نزد خود نگه دارید.
          </p>
          <div className="inline-block mt-5 px-5 py-3 rounded-xl font-extrabold text-lg tracking-wider" dir="ltr" style={{ background: 'var(--brand-soft)', color: 'var(--brand)' }}>
            {success.reference}
          </div>
          <div className="mt-7">
            <button
              type="button"
              onClick={() => setSuccess(null)}
              className="px-6 py-2.5 rounded-xl text-sm font-bold"
              style={{ background: 'var(--brand-solid)', color: 'var(--brand-contrast)' }}
            >
              ثبت درخواست جدید
            </button>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div dir="rtl" className="min-h-screen py-6 px-4 sm:px-6" style={{ background: 'var(--surface-alt)' }}>
      <div className="max-w-3xl mx-auto">
        <header className="mb-5 flex items-center justify-between gap-4">
          <div>
            <div className="text-xs font-medium" style={{ color: 'var(--brand)' }}>Solset</div>
            <h1 className="text-xl sm:text-2xl font-extrabold mt-1" style={{ color: 'var(--text)' }}>ثبت درخواست پروژه خورشیدی</h1>
            <p className="text-xs sm:text-sm mt-1.5" style={{ color: 'var(--text-muted)' }}>
              اطلاعات اولیه پروژه را در چهار گام تکمیل کنید تا کارشناسان ما با شما هماهنگ کنند.
            </p>
          </div>
        </header>

        <ol className="grid grid-cols-4 gap-2 mb-5">
          {STEPS.map((item) => {
            const active = item.id === step
            const done = item.id < step
            return (
              <li key={item.id} className="rounded-xl px-2 py-2.5 text-center" style={{
                background: active ? 'var(--brand-solid)' : 'var(--surface)',
                color: active ? 'var(--brand-contrast)' : done ? 'var(--brand)' : 'var(--text-muted)',
                border: '1px solid var(--border)',
              }}>
                <div className="text-[11px] font-bold">{done ? '✓' : item.id}</div>
                <div className="text-[10px] sm:text-xs font-medium mt-0.5 leading-4">{item.title}</div>
              </li>
            )
          })}
        </ol>

        <form onSubmit={handleSubmit} className="rounded-3xl p-5 sm:p-7" style={{ background: 'var(--surface)', border: '1px solid var(--border)', boxShadow: 'var(--shadow-md)' }}>
          {step === 1 && (
            <div className="space-y-4">
              <h2 className="text-base font-bold" style={{ color: 'var(--text)' }}>اطلاعات تماس</h2>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <Field label="نام کامل *">
                  <input
                    className={INPUT_CLASS} style={INPUT_STYLE} required
                    value={form.full_name}
                    onChange={(e) => updateField('full_name', e.target.value)}
                    autoComplete="name"
                  />
                </Field>
                <Field label="شماره تماس *" hint="نمونه: 09121234567">
                  <input
                    className={INPUT_CLASS} style={INPUT_STYLE} required dir="ltr"
                    value={form.phone}
                    onChange={(e) => updateField('phone', e.target.value)}
                    inputMode="tel" autoComplete="tel"
                  />
                </Field>
                <Field label="ایمیل *">
                  <input
                    type="email" className={INPUT_CLASS} style={INPUT_STYLE} required dir="ltr"
                    value={form.email}
                    onChange={(e) => updateField('email', e.target.value)}
                    autoComplete="email"
                  />
                </Field>
                <Field label="نام شرکت / سازمان">
                  <input
                    className={INPUT_CLASS} style={INPUT_STYLE}
                    value={form.company}
                    onChange={(e) => updateField('company', e.target.value)}
                    autoComplete="organization"
                  />
                </Field>
              </div>
            </div>
          )}

          {step === 2 && (
            <div className="space-y-5">
              <div className="space-y-4">
                <h2 className="text-base font-bold" style={{ color: 'var(--text)' }}>درخواست و ظرفیت</h2>
                <Field label="عنوان درخواست *" hint="مثال: ۵۰۰ واحد ۵ کیلوواتی پشت‌بام در ۳۱ استان">
                  <input
                    className={INPUT_CLASS} style={INPUT_STYLE} required
                    value={form.title}
                    onChange={(e) => updateField('title', e.target.value)}
                  />
                </Field>
                <Field label="توضیحات تکمیلی">
                  <textarea
                    rows={3} className={INPUT_CLASS} style={INPUT_STYLE}
                    value={form.description}
                    onChange={(e) => updateField('description', e.target.value)}
                  />
                </Field>
                <div>
                  <span className="block text-xs font-medium mb-1.5" style={{ color: 'var(--text)' }}>حالت ورود اطلاعات</span>
                  <div className="grid grid-cols-2 gap-2">
                    {[
                      { value: 'aggregate', label: 'تجمیعی', hint: 'تعداد واحد و ظرفیت کل' },
                      { value: 'detailed', label: 'تفصیلی', hint: 'فهرست سایت‌ها' },
                    ].map((mode) => {
                      const active = form.intake_mode === mode.value
                      return (
                        <button
                          key={mode.value} type="button"
                          onClick={() => updateField('intake_mode', mode.value)}
                          className="rounded-xl p-3 text-right transition"
                          style={{
                            background: active ? 'var(--brand-soft)' : 'var(--surface-2)',
                            border: `1px solid ${active ? 'var(--brand)' : 'var(--border)'}`,
                            color: active ? 'var(--brand)' : 'var(--text)',
                          }}
                        >
                          <span className="block text-sm font-bold">{mode.label}</span>
                          <span className="block text-[11px] mt-0.5" style={{ color: 'var(--text-muted)' }}>{mode.hint}</span>
                        </button>
                      )
                    })}
                  </div>
                </div>
              </div>

              {form.intake_mode === 'aggregate' ? (
                <div className="space-y-4 rounded-2xl p-4" style={{ background: 'var(--surface-2)', border: '1px solid var(--border)' }}>
                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                    <Field label="ظرفیت هر واحد (kW) *">
                      <input
                        type="number" min="0.01" step="0.01" dir="ltr"
                        className={INPUT_CLASS} style={INPUT_STYLE}
                        value={form.capacity_per_unit_kw}
                        onChange={(e) => updateField('capacity_per_unit_kw', e.target.value)}
                      />
                    </Field>
                    <Field label="تعداد واحد *">
                      <input
                        type="number" min="1" step="1" dir="ltr"
                        className={INPUT_CLASS} style={INPUT_STYLE}
                        value={form.unit_count}
                        onChange={(e) => updateField('unit_count', e.target.value)}
                      />
                    </Field>
                    <Field label="ظرفیت کل (kW)">
                      <input
                        readOnly dir="ltr" className={INPUT_CLASS}
                        style={{ ...INPUT_STYLE, color: 'var(--text-muted)' }}
                        value={aggregatePreview || '—'}
                      />
                    </Field>
                  </div>
                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                    <Field label="تعداد سایت *">
                      <input
                        type="number" min="1" step="1" dir="ltr"
                        className={INPUT_CLASS} style={INPUT_STYLE}
                        value={form.site_count}
                        onChange={(e) => updateField('site_count', e.target.value)}
                      />
                    </Field>
                    <Field label="استان" hint="در حالت چنداستانی می‌توانید خالی بگذارید">
                      <select
                        className={INPUT_CLASS} style={INPUT_STYLE}
                        value={form.province}
                        onChange={(e) => updateField('province', e.target.value)}
                      >
                        <option value="">انتخاب استان</option>
                        {PROVINCES.map((province) => (
                          <option key={province} value={province}>{province}</option>
                        ))}
                      </select>
                    </Field>
                    <Field label="شهر">
                      <input
                        className={INPUT_CLASS} style={INPUT_STYLE}
                        value={form.city}
                        onChange={(e) => updateField('city', e.target.value)}
                      />
                    </Field>
                  </div>

                  <div className="pt-2" style={{ borderTop: '1px solid var(--border)' }}>
                    <div className="flex items-center justify-between gap-3 mb-2">
                      <div>
                        <div className="text-xs font-bold" style={{ color: 'var(--text)' }}>پراکندگی استانی (اختیاری)</div>
                        <div className="text-[11px] mt-0.5" style={{ color: 'var(--text-muted)' }}>
                          اگر واحدها در چند استان پخش هستند، تعداد واحد هر استان را وارد کنید.
                        </div>
                      </div>
                      <button
                        type="button" onClick={addDistribution}
                        className="shrink-0 text-xs font-bold px-3 py-1.5 rounded-lg"
                        style={{ background: 'var(--brand-soft)', color: 'var(--brand)' }}
                      >
                        + افزودن استان
                      </button>
                    </div>
                    <div className="space-y-2">
                      {form.province_distribution.map((row, index) => (
                        <div key={index} className="grid grid-cols-[1fr_110px_auto] gap-2 items-center">
                          <select
                            aria-label={`استان ردیف ${index + 1}`}
                            className={INPUT_CLASS} style={INPUT_STYLE}
                            value={row.province}
                            onChange={(e) => updateDistribution(index, 'province', e.target.value)}
                          >
                            <option value="">انتخاب استان</option>
                            {PROVINCES.map((province) => (
                              <option key={province} value={province}>{province}</option>
                            ))}
                          </select>
                          <input
                            type="number" min="1" step="1" dir="ltr"
                            aria-label={`تعداد واحد استان ردیف ${index + 1}`}
                            placeholder="تعداد واحد"
                            className={INPUT_CLASS} style={INPUT_STYLE}
                            value={row.unit_count}
                            onChange={(e) => updateDistribution(index, 'unit_count', e.target.value)}
                          />
                          <button
                            type="button" onClick={() => removeDistribution(index)}
                            aria-label={`حذف ردیف ${index + 1}`}
                            className="w-9 h-9 rounded-lg text-sm font-bold"
                            style={{ background: 'var(--danger-soft)', color: 'var(--danger)' }}
                          >
                            ×
                          </button>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              ) : (
                <div className="space-y-3">
                  <div className="flex items-center justify-between gap-3">
                    <div>
                      <div className="text-sm font-bold" style={{ color: 'var(--text)' }}>سایت‌های پروژه</div>
                      <div className="text-[11px] mt-0.5" style={{ color: 'var(--text-muted)' }}>
                        برای هر سایت یک ردیف اضافه کنید (حداکثر ۱۰۰ سایت).
                      </div>
                    </div>
                    <button
                      type="button" onClick={addSite}
                      disabled={form.sites.length >= 100}
                      className="shrink-0 text-xs font-bold px-3 py-1.5 rounded-lg disabled:opacity-50"
                      style={{ background: 'var(--brand-soft)', color: 'var(--brand)' }}
                    >
                      + افزودن سایت
                    </button>
                  </div>

                  {form.sites.map((site, index) => (
                    <div key={index} className="rounded-2xl p-4" style={{ background: 'var(--surface-2)', border: '1px solid var(--border)' }}>
                      <div className="flex items-center justify-between mb-3">
                        <div className="text-xs font-bold" style={{ color: 'var(--text)' }}>سایت {index + 1}</div>
                        {form.sites.length > 1 && (
                          <button
                            type="button" onClick={() => removeSite(index)}
                            className="text-[11px] font-bold px-2.5 py-1 rounded-lg"
                            style={{ background: 'var(--danger-soft)', color: 'var(--danger)' }}
                          >
                            حذف سایت
                          </button>
                        )}
                      </div>
                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                        <Field label="نام سایت (اختیاری)">
                          <input
                            className={INPUT_CLASS} style={INPUT_STYLE}
                            value={site.name}
                            onChange={(e) => updateSite(index, 'name', e.target.value)}
                          />
                        </Field>
                        <Field label="نوع نصب">
                          <select
                            className={INPUT_CLASS} style={INPUT_STYLE}
                            value={site.installation_type}
                            onChange={(e) => updateSite(index, 'installation_type', e.target.value)}
                          >
                            <option value="">مطابق انتخاب کلی</option>
                            {INSTALLATION_TYPES.map((item) => (
                              <option key={item.value} value={item.value}>{item.label}</option>
                            ))}
                          </select>
                        </Field>
                        <Field label="استان *">
                          <select
                            className={INPUT_CLASS} style={INPUT_STYLE}
                            value={site.province}
                            onChange={(e) => updateSite(index, 'province', e.target.value)}
                          >
                            <option value="">انتخاب استان</option>
                            {PROVINCES.map((province) => (
                              <option key={province} value={province}>{province}</option>
                            ))}
                          </select>
                        </Field>
                        <Field label="شهر *">
                          <input
                            className={INPUT_CLASS} style={INPUT_STYLE}
                            value={site.city}
                            onChange={(e) => updateSite(index, 'city', e.target.value)}
                          />
                        </Field>
                        <Field label="تعداد واحد *">
                          <input
                            type="number" min="1" step="1" dir="ltr"
                            className={INPUT_CLASS} style={INPUT_STYLE}
                            value={site.unit_count}
                            onChange={(e) => updateSite(index, 'unit_count', e.target.value)}
                          />
                        </Field>
                        <Field label="ظرفیت هر واحد (kW) *">
                          <input
                            type="number" min="0.01" step="0.01" dir="ltr"
                            className={INPUT_CLASS} style={INPUT_STYLE}
                            value={site.capacity_per_unit_kw}
                            onChange={(e) => updateSite(index, 'capacity_per_unit_kw', e.target.value)}
                          />
                        </Field>
                      </div>
                    </div>
                  ))}
                  <div className="rounded-xl px-4 py-3 text-sm flex items-center justify-between" style={{ background: 'var(--brand-soft)', color: 'var(--brand)' }}>
                    <span>ظرفیت کل محاسبه‌شده</span>
                    <span className="font-extrabold" dir="ltr">{detailedPreview.toFixed(2)} kW</span>
                  </div>
                </div>
              )}
            </div>
          )}

          {step === 3 && (
            <div className="space-y-4">
              <h2 className="text-base font-bold" style={{ color: 'var(--text)' }}>مشخصات فنی و قرارداد</h2>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                <Field label="نوع نصب *">
                  <select
                    className={INPUT_CLASS} style={INPUT_STYLE}
                    value={form.installation_type}
                    onChange={(e) => updateField('installation_type', e.target.value)}
                  >
                    {INSTALLATION_TYPES.map((item) => (
                      <option key={item.value} value={item.value}>{item.label}</option>
                    ))}
                  </select>
                </Field>
                <Field label="نوع قرارداد *">
                  <select
                    className={INPUT_CLASS} style={INPUT_STYLE}
                    value={form.contract_type}
                    onChange={(e) => updateField('contract_type', e.target.value)}
                  >
                    {CONTRACT_TYPES.map((item) => (
                      <option key={item.value} value={item.value}>{item.label}</option>
                    ))}
                  </select>
                </Field>
                <Field label="نوع تأمین مالی *">
                  <select
                    className={INPUT_CLASS} style={INPUT_STYLE}
                    value={form.financing_type}
                    onChange={(e) => updateField('financing_type', e.target.value)}
                  >
                    {FINANCING_TYPES.map((item) => (
                      <option key={item.value} value={item.value}>{item.label}</option>
                    ))}
                  </select>
                </Field>
              </div>
              <p className="text-xs leading-6" style={{ color: 'var(--text-muted)' }}>
                این اطلاعات برای انتخاب مسیر فنی و مالی مناسب بررسی می‌شود و در مراحل بعدی قابل تکمیل است.
              </p>
            </div>
          )}

          {step === 4 && (
            <div className="space-y-5">
              <h2 className="text-base font-bold" style={{ color: 'var(--text)' }}>بازبینی و تأیید</h2>
              <div className="rounded-2xl p-4" style={{ background: 'var(--surface-2)', border: '1px solid var(--border)' }}>
                <SummaryRow label="نام کامل" value={form.full_name} />
                <SummaryRow label="ایمیل" value={form.email} />
                <SummaryRow label="شماره تماس" value={form.phone} />
                <SummaryRow label="شرکت" value={form.company} />
                <SummaryRow label="عنوان درخواست" value={form.title} />
                <SummaryRow label="حالت ورودی" value={form.intake_mode === 'aggregate' ? 'تجمیعی' : 'تفصیلی'} />
                {form.intake_mode === 'aggregate' ? (
                  <>
                    <SummaryRow label="ظرفیت هر واحد" value={form.capacity_per_unit_kw ? `${form.capacity_per_unit_kw} kW` : ''} />
                    <SummaryRow label="تعداد واحد" value={form.unit_count} />
                    <SummaryRow label="ظرفیت کل" value={aggregatePreview ? `${aggregatePreview} kW` : ''} />
                    <SummaryRow label="تعداد سایت" value={form.site_count} />
                    <SummaryRow
                      label="استان / شهر"
                      value={[form.province, form.city].filter(Boolean).join(' / ')}
                    />
                    <SummaryRow
                      label="پراکندگی استانی"
                      value={activeDistributionRows().map((row) => `${row.province}: ${row.unit_count}`).join('، ')}
                    />
                  </>
                ) : (
                  <>
                    <SummaryRow label="تعداد سایت‌ها" value={String(form.sites.length)} />
                    <SummaryRow
                      label="تعداد کل واحد"
                      value={String(form.sites.reduce((sum, site) => sum + (Number(site.unit_count) || 0), 0))}
                    />
                    <SummaryRow label="ظرفیت کل" value={`${detailedPreview.toFixed(2)} kW`} />
                  </>
                )}
                <SummaryRow label="نوع نصب" value={installationLabel} />
                <SummaryRow label="نوع قرارداد" value={contractLabel} />
                <SummaryRow label="تأمین مالی" value={financingLabel} />
              </div>

              <label className="flex items-start gap-3 rounded-2xl p-4 cursor-pointer" style={{ background: 'var(--brand-soft)', border: '1px solid var(--border)' }}>
                <input
                  type="checkbox"
                  className="mt-1 w-4 h-4 shrink-0"
                  checked={form.consent_given}
                  onChange={(e) => updateField('consent_given', e.target.checked)}
                />
                <span className="text-xs leading-6" style={{ color: 'var(--text)' }}>
                  با ثبت این درخواست موافقم اطلاعات تماس و مشخصات پروژه‌ام برای بررسی و پیگیری درخواست توسط تیم فروش سولست استفاده شود.
                </span>
              </label>
            </div>
          )}

          {formError && (
            <div className="mt-4 rounded-xl px-4 py-3 text-sm" style={{ background: 'var(--danger-soft)', color: 'var(--danger)' }}>
              {formError}
            </div>
          )}

          <div className="mt-6 flex items-center justify-between gap-3">
            <button
              type="button"
              onClick={goBack}
              disabled={step === 1 || submitting}
              className="px-5 py-2.5 rounded-xl text-sm font-bold disabled:opacity-40"
              style={{ background: 'var(--surface-2)', color: 'var(--text)', border: '1px solid var(--border)' }}
            >
              مرحله قبل
            </button>

            {step < 4 ? (
              <button
                type="button"
                onClick={goNext}
                className="px-6 py-2.5 rounded-xl text-sm font-bold"
                style={{ background: 'var(--brand-solid)', color: 'var(--brand-contrast)' }}
              >
                مرحله بعد
              </button>
            ) : (
              <button
                type="submit"
                disabled={submitting}
                className="px-6 py-2.5 rounded-xl text-sm font-bold disabled:opacity-50"
                style={{ background: 'var(--brand-solid)', color: 'var(--brand-contrast)' }}
              >
                {submitting ? 'در حال ثبت...' : 'ثبت درخواست'}
              </button>
            )}
          </div>
        </form>

        <p className="text-center text-[11px] mt-4 leading-5" style={{ color: 'var(--text-muted)' }}>
          اطلاعات شما فقط برای بررسی این درخواست استفاده می‌شود.
        </p>
      </div>
    </div>
  )
}
