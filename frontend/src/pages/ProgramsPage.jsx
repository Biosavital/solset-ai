import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  AlertTriangle, CheckCircle2, Layers, MapPin, Pencil, Plus, RefreshCw, X,
} from 'lucide-react'
import api from '../api/client'
import { fetchAll } from '../lib/fetchAll'
import { useAuth } from '../context/AuthContext'
import { canAny } from '../lib/permissions'

const STATUS_LABELS = {
  draft: 'پیش‌نویس',
  active: 'فعال',
  on_hold: 'متوقف',
  completed: 'تکمیل‌شده',
  cancelled: 'لغوشده',
}

const STATUS_STYLES = {
  draft: 'bg-slate-100 text-slate-700 dark:bg-slate-700 dark:text-slate-200',
  active: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-200',
  on_hold: 'bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-200',
  completed: 'bg-purple-100 text-purple-800 dark:bg-purple-900/40 dark:text-purple-200',
  cancelled: 'bg-red-100 text-red-800 dark:bg-red-900/40 dark:text-red-200',
}

const SCALE_LABELS = {
  micro: 'خرد',
  small: 'کوچک',
  medium: 'متوسط',
  large: 'بزرگ',
}

const EMPTY_PROGRAM_FORM = {
  project: '',
  code: '',
  name: '',
  description: '',
  status: 'draft',
}

const EMPTY_PACKAGE_FORM = {
  name: '',
  province: '',
  description: '',
}

const CARD_STYLE = {
  background: 'var(--surface)',
  border: '1px solid var(--border)',
}

const INPUT_STYLE = {
  background: 'var(--surface-alt)',
  color: 'var(--text)',
  border: '1px solid var(--border)',
}

function flattenErrors(error) {
  const data = error?.response?.data
  if (!data) return 'خطا در ارتباط با سرور. لطفاً دوباره تلاش کنید.'
  if (typeof data === 'string') return data
  if (Array.isArray(data)) return data.join(' ')
  if (data.detail) return data.detail
  return Object.entries(data)
    .map(([key, value]) => {
      const text = Array.isArray(value)
        ? value.join(' ')
        : typeof value === 'object'
          ? JSON.stringify(value)
          : String(value)
      return `${key}: ${text}`
    })
    .join(' | ')
}

function formatNumber(value, digits = 0) {
  const number = Number(value || 0)
  if (!Number.isFinite(number)) return '0'
  return number.toLocaleString('fa-IR', { maximumFractionDigits: digits })
}

function formatCapacity(value) {
  const number = Number(value || 0)
  if (!Number.isFinite(number)) return '0'
  return number.toLocaleString('fa-IR', { maximumFractionDigits: 2 })
}

function Field({ label, children, className = '' }) {
  return (
    <label className={`block ${className}`}>
      <span className="mb-1 block text-xs font-medium" style={{ color: 'var(--text-muted)' }}>
        {label}
      </span>
      {children}
    </label>
  )
}

export default function ProgramsPage() {
  const { user } = useAuth()
  const canEdit = canAny(user, ['can_create_project', 'can_edit_project'])

  const [programs, setPrograms] = useState([])
  const [projects, setProjects] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [selectedId, setSelectedId] = useState(null)

  const [modalOpen, setModalOpen] = useState(false)
  const [editingProgram, setEditingProgram] = useState(null)
  const [form, setForm] = useState(EMPTY_PROGRAM_FORM)
  const [formError, setFormError] = useState('')
  const [saving, setSaving] = useState(false)

  const [packageForm, setPackageForm] = useState(EMPTY_PACKAGE_FORM)
  const [packageError, setPackageError] = useState('')
  const [packageSaving, setPackageSaving] = useState(false)
  const [adoptingId, setAdoptingId] = useState(null)

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const [programList, projectList] = await Promise.all([
        fetchAll('/programs/'),
        fetchAll('/projects/').catch(() => []),
      ])
      setPrograms(programList)
      setProjects(projectList)
      setSelectedId((previous) => {
        if (previous && programList.some((item) => item.id === previous)) return previous
        return programList.length ? programList[0].id : null
      })
    } catch (err) {
      setError(flattenErrors(err))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => { load() }, [load])

  const selectedProgram = useMemo(
    () => programs.find((item) => item.id === selectedId) || null,
    [programs, selectedId],
  )

  function openCreate() {
    setEditingProgram(null)
    setForm({
      ...EMPTY_PROGRAM_FORM,
      project: projects.length ? String(projects[0].id) : '',
    })
    setFormError('')
    setModalOpen(true)
  }

  function openEdit(program) {
    setEditingProgram(program)
    setForm({
      project: program.project ? String(program.project) : '',
      code: program.code || '',
      name: program.name || '',
      description: program.description || '',
      status: program.status || 'draft',
    })
    setFormError('')
    setModalOpen(true)
  }

  function closeModal() {
    if (saving) return
    setModalOpen(false)
    setEditingProgram(null)
    setFormError('')
  }

  async function handleProgramSubmit(event) {
    event.preventDefault()
    setFormError('')
    const name = form.name.trim()
    if (!form.project) {
      setFormError('انتخاب پروژه الزامی است.')
      return
    }
    if (!name) {
      setFormError('نام برنامه الزامی است.')
      return
    }
    const payload = {
      project: form.project,
      code: form.code.trim(),
      name,
      description: form.description.trim(),
      status: form.status,
    }
    setSaving(true)
    try {
      const response = editingProgram
        ? await api.patch(`/programs/${editingProgram.id}/`, payload)
        : await api.post('/programs/', payload)
      const savedId = response.data?.id
      setModalOpen(false)
      setEditingProgram(null)
      setNotice(editingProgram ? 'برنامه ویرایش شد.' : 'برنامه جدید ثبت شد.')
      await load()
      if (savedId) setSelectedId(savedId)
    } catch (err) {
      setFormError(flattenErrors(err))
    } finally {
      setSaving(false)
    }
  }

  async function handleAddPackage(event) {
    event.preventDefault()
    setPackageError('')
    if (!selectedProgram) return
    const name = packageForm.name.trim()
    if (!name) {
      setPackageError('نام بسته الزامی است.')
      return
    }
    setPackageSaving(true)
    try {
      await api.post('/packages/', {
        program: selectedProgram.id,
        name,
        province: packageForm.province.trim(),
        description: packageForm.description.trim(),
      })
      setPackageForm(EMPTY_PACKAGE_FORM)
      setNotice(`بسته «${name}» به برنامه اضافه شد.`)
      await load()
    } catch (err) {
      setPackageError(flattenErrors(err))
    } finally {
      setPackageSaving(false)
    }
  }

  async function handleAdopt(program) {
    if (!window.confirm(
      `سایت‌های متصل به سرنخ برنامه «${program.name}» به این برنامه منتقل شوند؟`,
    )) return
    setAdoptingId(program.id)
    setError('')
    setNotice('')
    try {
      const { data } = await api.post(`/programs/${program.id}/adopt-lead-sites/`)
      setNotice(
        `انتقال انجام شد: ${formatNumber(data.assigned)} سایت منتقل و ` +
        `${formatNumber(data.packages_created)} بسته استانی ایجاد شد.`,
      )
      await load()
    } catch (err) {
      setError(flattenErrors(err))
    } finally {
      setAdoptingId(null)
    }
  }

  return (
    <div dir="rtl" className="space-y-4">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <span
            className="inline-flex h-10 w-10 items-center justify-center rounded-xl"
            style={{ background: 'var(--brand-soft)', color: 'var(--brand)' }}
          >
            <Layers size={21} aria-hidden="true" />
          </span>
          <div>
            <h1 className="text-2xl font-extrabold" style={{ color: 'var(--text)' }}>
              برنامه‌ها و بسته‌ها
            </h1>
            <p className="text-xs" style={{ color: 'var(--text-muted)' }}>
              برنامه‌های چندسایتی پروژه‌ها و گروه‌های استانی (Package)
            </p>
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Link to="/sites" className="ui-btn ui-btn-ghost">
            <MapPin size={16} aria-hidden="true" />
            نقشه سایت‌ها
          </Link>
          <button
            type="button"
            className="ui-btn ui-btn-ghost"
            onClick={load}
            disabled={loading}
          >
            <RefreshCw size={16} className={loading ? 'animate-spin' : ''} aria-hidden="true" />
            بروزرسانی
          </button>
          {canEdit && (
            <button type="button" className="ui-btn ui-btn-primary" onClick={openCreate}>
              <Plus size={16} aria-hidden="true" />
              برنامه جدید
            </button>
          )}
        </div>
      </header>

      {notice && (
        <div
          className="flex items-start gap-2 rounded-xl p-3 text-sm"
          style={{ background: 'var(--brand-soft)', color: 'var(--brand)' }}
          role="status"
        >
          <CheckCircle2 size={17} className="mt-0.5 shrink-0" aria-hidden="true" />
          <span className="flex-1">{notice}</span>
          <button type="button" onClick={() => setNotice('')} aria-label="بستن پیام">
            <X size={15} aria-hidden="true" />
          </button>
        </div>
      )}

      {error && (
        <div
          className="flex items-start gap-2 rounded-xl p-3 text-sm"
          style={{ background: 'rgba(220,38,38,0.1)', color: 'var(--danger)' }}
          role="alert"
        >
          <AlertTriangle size={17} className="mt-0.5 shrink-0" aria-hidden="true" />
          <span className="flex-1">{error}</span>
        </div>
      )}

      {loading && programs.length === 0 ? (
        <div className="rounded-2xl p-10 text-center text-sm" style={{ ...CARD_STYLE, color: 'var(--text-muted)' }}>
          در حال بارگذاری برنامه‌ها...
        </div>
      ) : programs.length === 0 ? (
        <div className="rounded-2xl p-10 text-center" style={CARD_STYLE}>
          <p className="text-sm" style={{ color: 'var(--text-muted)' }}>
            هنوز برنامه‌ای ثبت نشده است. برنامه‌ها پس از قرارداد و روی پروژه‌ها تعریف می‌شوند.
          </p>
          {canEdit && (
            <button type="button" className="ui-btn ui-btn-primary mt-4" onClick={openCreate}>
              <Plus size={16} aria-hidden="true" />
              ثبت اولین برنامه
            </button>
          )}
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4 xl:grid-cols-[1.25fr_1fr]">
          <section className="space-y-3">
            {programs.map((program) => {
              const active = program.id === selectedId
              return (
                <article
                  key={program.id}
                  onClick={() => setSelectedId(program.id)}
                  className="cursor-pointer rounded-2xl p-4 shadow-sm transition-shadow"
                  style={{
                    ...CARD_STYLE,
                    borderColor: active ? 'var(--brand)' : 'var(--border)',
                    boxShadow: active ? '0 0 0 1px var(--brand)' : undefined,
                  }}
                >
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-mono text-xs" dir="ltr" style={{ color: 'var(--text-muted)' }}>
                          {program.code}
                        </span>
                        <span className={`ui-chip ${STATUS_STYLES[program.status] || ''}`}>
                          {STATUS_LABELS[program.status] || program.status}
                        </span>
                      </div>
                      <h2 className="mt-1 truncate text-base font-bold" style={{ color: 'var(--text)' }}>
                        {program.name}
                      </h2>
                      <div className="mt-1 text-xs" style={{ color: 'var(--text-muted)' }}>
                        پروژه: {program.project_code} — {program.project_name}
                      </div>
                      {program.description && (
                        <p className="mt-2 line-clamp-2 text-xs leading-5" style={{ color: 'var(--text-muted)' }}>
                          {program.description}
                        </p>
                      )}
                    </div>
                    <div className="flex flex-wrap items-center gap-1.5">
                      {canEdit && program.lead && (
                        <button
                          type="button"
                          className="ui-btn ui-btn-ghost !min-h-0 !px-2.5 !py-1.5 text-xs"
                          disabled={adoptingId === program.id}
                          onClick={(event) => {
                            event.stopPropagation()
                            handleAdopt(program)
                          }}
                          title={program.lead_title ? `سرنخ: ${program.lead_title}` : ''}
                        >
                          {adoptingId === program.id ? 'در حال انتقال...' : 'انتقال سایت‌های سرنخ'}
                        </button>
                      )}
                      {canEdit && (
                        <button
                          type="button"
                          className="ui-btn ui-btn-ghost !min-h-0 !px-2.5 !py-1.5 text-xs"
                          onClick={(event) => {
                            event.stopPropagation()
                            openEdit(program)
                          }}
                        >
                          <Pencil size={13} aria-hidden="true" />
                          ویرایش
                        </button>
                      )}
                    </div>
                  </div>

                  <div className="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-4">
                    <div className="rounded-xl px-3 py-2" style={{ background: 'var(--surface-alt)' }}>
                      <div className="text-[11px]" style={{ color: 'var(--text-muted)' }}>سایت‌ها</div>
                      <div className="text-sm font-bold" style={{ color: 'var(--text)' }}>
                        {formatNumber(program.sites_count)}
                      </div>
                    </div>
                    <div className="rounded-xl px-3 py-2" style={{ background: 'var(--surface-alt)' }}>
                      <div className="text-[11px]" style={{ color: 'var(--text-muted)' }}>بسته‌ها</div>
                      <div className="text-sm font-bold" style={{ color: 'var(--text)' }}>
                        {formatNumber(program.packages_count)}
                      </div>
                    </div>
                    <div className="rounded-xl px-3 py-2" style={{ background: 'var(--surface-alt)' }}>
                      <div className="text-[11px]" style={{ color: 'var(--text-muted)' }}>ظرفیت کل</div>
                      <div className="text-sm font-bold" dir="ltr" style={{ color: 'var(--text)' }}>
                        {formatCapacity(program.total_capacity_kw)} kW
                      </div>
                    </div>
                    <div className="rounded-xl px-3 py-2" style={{ background: 'var(--surface-alt)' }}>
                      <div className="text-[11px]" style={{ color: 'var(--text-muted)' }}>واحدها</div>
                      <div className="text-sm font-bold" style={{ color: 'var(--text)' }}>
                        {formatNumber(program.total_units)}
                      </div>
                    </div>
                  </div>
                </article>
              )
            })}
          </section>

          <aside className="h-fit rounded-2xl p-4 shadow-sm xl:sticky xl:top-20" style={CARD_STYLE}>
            {selectedProgram ? (
              <div className="space-y-4">
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <h2 className="text-base font-bold" style={{ color: 'var(--text)' }}>
                      جزئیات برنامه
                    </h2>
                    <span className="font-mono text-xs" dir="ltr" style={{ color: 'var(--text-muted)' }}>
                      {selectedProgram.code}
                    </span>
                  </div>
                  <p className="mt-1 text-sm font-medium" style={{ color: 'var(--text)' }}>
                    {selectedProgram.name}
                  </p>
                  {selectedProgram.lead_title && (
                    <p className="mt-1 text-xs" style={{ color: 'var(--text-muted)' }}>
                      سرنخ مرتبط: {selectedProgram.lead_title}
                    </p>
                  )}
                </div>

                <div className="grid grid-cols-2 gap-2 text-xs">
                  <div className="rounded-xl p-3" style={{ background: 'var(--surface-alt)' }}>
                    <div style={{ color: 'var(--text-muted)' }}>ظرفیت کل</div>
                    <div className="mt-1 font-bold" style={{ color: 'var(--text)' }}>
                      {formatCapacity(selectedProgram.total_capacity_kw)} kW
                    </div>
                    <div className="text-[11px]" style={{ color: 'var(--text-muted)' }}>
                      {formatNumber(Number(selectedProgram.total_capacity_kw || 0) / 1000, 2)} MW
                    </div>
                  </div>
                  <div className="rounded-xl p-3" style={{ background: 'var(--surface-alt)' }}>
                    <div style={{ color: 'var(--text-muted)' }}>توزیع مقیاس</div>
                    <div className="mt-1 space-y-0.5">
                      {Object.entries(selectedProgram.scale_breakdown || {}).map(([band, count]) => (
                        <div key={band} className="flex items-center justify-between gap-2">
                          <span style={{ color: 'var(--text-muted)' }}>{SCALE_LABELS[band] || band}</span>
                          <span className="font-bold" style={{ color: 'var(--text)' }}>{formatNumber(count)}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>

                {selectedProgram.province_distribution &&
                  Object.keys(selectedProgram.province_distribution).length > 0 && (
                    <div>
                      <div className="mb-1.5 text-xs font-medium" style={{ color: 'var(--text-muted)' }}>
                        توزیع استانی (واحد)
                      </div>
                      <div className="flex flex-wrap gap-1.5">
                        {Object.entries(selectedProgram.province_distribution).map(([province, units]) => (
                          <span
                            key={province}
                            className="rounded-full px-2.5 py-1 text-[11px]"
                            style={{ background: 'var(--brand-soft)', color: 'var(--brand)' }}
                          >
                            {province}: {formatNumber(units)}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}

                <div>
                  <h3 className="mb-2 text-sm font-bold" style={{ color: 'var(--text)' }}>
                    بسته‌ها / گروه‌های استانی
                  </h3>
                  {(selectedProgram.packages || []).length === 0 ? (
                    <div
                      className="rounded-xl p-3 text-xs"
                      style={{ background: 'var(--surface-alt)', color: 'var(--text-muted)' }}
                    >
                      هنوز بسته‌ای برای این برنامه ثبت نشده است.
                    </div>
                  ) : (
                    <div className="space-y-2">
                      {(selectedProgram.packages || []).map((pkg) => (
                        <div
                          key={pkg.id}
                          className="flex flex-wrap items-center justify-between gap-2 rounded-xl px-3 py-2"
                          style={{ background: 'var(--surface-alt)', border: '1px solid var(--border)' }}
                        >
                          <div className="min-w-0">
                            <div className="text-sm font-medium" style={{ color: 'var(--text)' }}>
                              {pkg.name}
                            </div>
                            <div className="text-[11px]" style={{ color: 'var(--text-muted)' }}>
                              {pkg.province || 'بدون استان'} · {formatNumber(pkg.sites_count)} سایت
                            </div>
                          </div>
                          <span className="text-xs font-medium" dir="ltr" style={{ color: 'var(--brand)' }}>
                            {formatCapacity(pkg.total_capacity_kw)} kW
                          </span>
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                {canEdit && (
                  <form
                    onSubmit={handleAddPackage}
                    className="space-y-3 rounded-2xl p-3"
                    style={{ background: 'var(--surface-alt)', border: '1px solid var(--border)' }}
                  >
                    <div className="text-sm font-bold" style={{ color: 'var(--text)' }}>
                      افزودن بسته جدید
                    </div>
                    {packageError && (
                      <div className="text-xs" style={{ color: 'var(--danger)' }}>
                        {packageError}
                      </div>
                    )}
                    <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                      <Field label="نام بسته *">
                        <input
                          type="text"
                          className="ui-input"
                          style={INPUT_STYLE}
                          value={packageForm.name}
                          onChange={(event) => setPackageForm((previous) => ({ ...previous, name: event.target.value }))}
                          placeholder="مثلاً بسته تهران"
                          required
                        />
                      </Field>
                      <Field label="استان">
                        <input
                          type="text"
                          className="ui-input"
                          style={INPUT_STYLE}
                          value={packageForm.province}
                          onChange={(event) => setPackageForm((previous) => ({ ...previous, province: event.target.value }))}
                          placeholder="مثلاً تهران"
                        />
                      </Field>
                    </div>
                    <Field label="توضیحات">
                      <input
                        type="text"
                        className="ui-input"
                        style={INPUT_STYLE}
                        value={packageForm.description}
                        onChange={(event) => setPackageForm((previous) => ({ ...previous, description: event.target.value }))}
                      />
                    </Field>
                    <button type="submit" className="ui-btn ui-btn-primary w-full" disabled={packageSaving}>
                      <Plus size={16} aria-hidden="true" />
                      {packageSaving ? 'در حال ثبت...' : 'افزودن بسته'}
                    </button>
                  </form>
                )}
              </div>
            ) : (
              <div className="p-4 text-center text-sm" style={{ color: 'var(--text-muted)' }}>
                یک برنامه را برای مشاهده بسته‌ها انتخاب کنید.
              </div>
            )}
          </aside>
        </div>
      )}

      {modalOpen && (
        <div
          className="fixed inset-0 z-[1000] flex items-start justify-center overflow-y-auto bg-black/50 p-3 sm:p-6"
          role="dialog"
          aria-modal="true"
          aria-label={editingProgram ? 'ویرایش برنامه' : 'برنامه جدید'}
          onMouseDown={(event) => {
            if (event.target === event.currentTarget) closeModal()
          }}
        >
          <div
            className="my-2 w-full max-w-xl rounded-2xl shadow-2xl"
            style={{ background: 'var(--surface)', border: '1px solid var(--border)' }}
          >
            <div
              className="flex items-center justify-between gap-3 px-4 py-3 sm:px-5"
              style={{ borderBottom: '1px solid var(--border)' }}
            >
              <h2 className="text-lg font-bold" style={{ color: 'var(--text)' }}>
                {editingProgram ? 'ویرایش برنامه' : 'ثبت برنامه جدید'}
              </h2>
              <button
                type="button"
                onClick={closeModal}
                className="inline-flex h-9 w-9 items-center justify-center rounded-lg"
                style={{ background: 'var(--surface-2)', color: 'var(--text)' }}
                aria-label="بستن"
              >
                <X size={18} aria-hidden="true" />
              </button>
            </div>
            <form onSubmit={handleProgramSubmit} className="space-y-3 p-4 sm:p-5">
              {formError && (
                <div
                  className="rounded-xl p-3 text-sm"
                  style={{ background: 'rgba(220,38,38,0.1)', color: 'var(--danger)' }}
                  role="alert"
                >
                  {formError}
                </div>
              )}
              <Field label="پروژه *">
                <select
                  className="ui-input"
                  style={INPUT_STYLE}
                  value={form.project}
                  onChange={(event) => setForm((previous) => ({ ...previous, project: event.target.value }))}
                  required
                >
                  <option value="">انتخاب پروژه...</option>
                  {projects.map((project) => (
                    <option key={project.id} value={project.id}>
                      {project.code} — {project.name}
                    </option>
                  ))}
                </select>
              </Field>
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-[1fr_160px]">
                <Field label="نام برنامه *">
                  <input
                    type="text"
                    className="ui-input"
                    style={INPUT_STYLE}
                    value={form.name}
                    onChange={(event) => setForm((previous) => ({ ...previous, name: event.target.value }))}
                    required
                  />
                </Field>
                <Field label="کد برنامه (اختیاری)">
                  <input
                    type="text"
                    dir="ltr"
                    className="ui-input"
                    style={INPUT_STYLE}
                    placeholder="در صورت خالی بودن خودکار"
                    value={form.code}
                    onChange={(event) => setForm((previous) => ({ ...previous, code: event.target.value }))}
                  />
                </Field>
              </div>
              <Field label="وضعیت">
                <select
                  className="ui-input"
                  style={INPUT_STYLE}
                  value={form.status}
                  onChange={(event) => setForm((previous) => ({ ...previous, status: event.target.value }))}
                >
                  {Object.entries(STATUS_LABELS).map(([value, label]) => (
                    <option key={value} value={value}>{label}</option>
                  ))}
                </select>
              </Field>
              <Field label="توضیحات">
                <textarea
                  rows={3}
                  className="ui-input"
                  style={INPUT_STYLE}
                  value={form.description}
                  onChange={(event) => setForm((previous) => ({ ...previous, description: event.target.value }))}
                />
              </Field>
              <div
                className="flex flex-wrap items-center justify-end gap-2 pt-2"
                style={{ borderTop: '1px solid var(--border)' }}
              >
                <button type="button" className="ui-btn ui-btn-ghost" onClick={closeModal} disabled={saving}>
                  انصراف
                </button>
                <button type="submit" className="ui-btn ui-btn-primary" disabled={saving}>
                  {saving ? 'در حال ذخیره...' : editingProgram ? 'ذخیره تغییرات' : 'ثبت برنامه'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
