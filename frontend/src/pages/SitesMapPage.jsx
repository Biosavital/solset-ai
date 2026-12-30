import { useEffect, useMemo, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  AlertTriangle, Layers, List, Map as MapIcon, MapPin, Pencil, Plus,
  RefreshCw, Search, X, Zap,
} from 'lucide-react'
import api from '../api/client'
import { fetchAll } from '../lib/fetchAll'
import { useDebouncedValue } from '../hooks/useDebouncedValue'
import { useAuth } from '../context/AuthContext'
import { canAny } from '../lib/permissions'
import SitesMap from '../components/map/SitesMap'
import LocationPicker from '../components/map/LocationPicker'

const STATUS_LABELS = {
  planned: 'برنامه‌ریزی‌شده',
  active: 'فعال',
  completed: 'تکمیل‌شده',
  on_hold: 'متوقف',
  cancelled: 'لغوشده',
}

const STATUS_STYLES = {
  planned: 'bg-blue-100 text-blue-800 dark:bg-blue-900/40 dark:text-blue-200',
  active: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-200',
  completed: 'bg-purple-100 text-purple-800 dark:bg-purple-900/40 dark:text-purple-200',
  on_hold: 'bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-200',
  cancelled: 'bg-red-100 text-red-800 dark:bg-red-900/40 dark:text-red-200',
}

const SCALE_LABELS = {
  micro: 'خرد (≤1 MW)',
  small: 'کوچک (1–5 MW)',
  medium: 'متوسط (5–30 MW)',
  large: 'بزرگ (>30 MW)',
}

const INSTALLATION_LABELS = {
  ground: 'زمینی',
  roof: 'پشت‌بام',
  other: 'سایر',
}

const EMPTY_FILTERS = {
  province: '',
  scale: '',
  status: '',
  installation_type: '',
  min_capacity: '',
  max_capacity: '',
  program: '',
  project: '',
  search: '',
}

const EMPTY_FORM = {
  program: '',
  package: '',
  lead: '',
  name: '',
  province: '',
  city: '',
  address: '',
  latitude: '',
  longitude: '',
  unit_count: '1',
  capacity_per_unit_kw: '',
  installation_type: '',
  status: 'planned',
}

const EMPTY_MAP = {
  count: 0,
  unmapped_count: 0,
  total_count: 0,
  total_capacity_kw: '0.00',
  total_units: 0,
  features: [],
  by_province: [],
  by_status: {},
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

function buildParams(filters, search) {
  const params = {}
  const values = { ...filters, search }
  for (const [key, value] of Object.entries(values)) {
    if (value !== '' && value !== null && value !== undefined) {
      params[key] = value
    }
  }
  return params
}

function formatKwh(value) {
  const number = Number(value || 0)
  if (!Number.isFinite(number)) return '0'
  return number.toLocaleString('fa-IR', { maximumFractionDigits: 2 })
}

function formatCapacityMw(value) {
  const number = Number(value || 0)
  if (!Number.isFinite(number)) return '0'
  return (number / 1000).toLocaleString('fa-IR', { maximumFractionDigits: 2 })
}

function KpiCard({ label, value, hint, icon: Icon }) {
  return (
    <div className="rounded-xl p-4 shadow-sm flex items-start gap-3" style={CARD_STYLE}>
      <span
        className="inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-xl"
        style={{ background: 'var(--brand-soft)', color: 'var(--brand)' }}
      >
        <Icon size={19} aria-hidden="true" />
      </span>
      <div className="min-w-0">
        <div className="text-xs" style={{ color: 'var(--text-muted)' }}>{label}</div>
        <div className="mt-0.5 text-xl font-extrabold" style={{ color: 'var(--text)' }}>{value}</div>
        {hint && <div className="mt-0.5 text-[11px]" style={{ color: 'var(--text-muted)' }}>{hint}</div>}
      </div>
    </div>
  )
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

export default function SitesMapPage() {
  const { user } = useAuth()
  const canEdit = canAny(user, ['can_create_project', 'can_edit_project'])

  const [filters, setFilters] = useState(EMPTY_FILTERS)
  const debouncedSearch = useDebouncedValue(filters.search, 350)
  const [view, setView] = useState('map')
  const [mapData, setMapData] = useState(EMPTY_MAP)
  const [sites, setSites] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [refreshKey, setRefreshKey] = useState(0)
  const [selectedId, setSelectedId] = useState(null)
  const [provinceOptions, setProvinceOptions] = useState([])
  const [programs, setPrograms] = useState([])
  const [projects, setProjects] = useState([])
  const [packages, setPackages] = useState([])
  const [leads, setLeads] = useState([])

  const [modalOpen, setModalOpen] = useState(false)
  const [editingSite, setEditingSite] = useState(null)
  const [form, setForm] = useState(EMPTY_FORM)
  const [formError, setFormError] = useState('')
  const [saving, setSaving] = useState(false)

  const requestSeq = useRef(0)

  const params = useMemo(
    () => buildParams(filters, debouncedSearch),
    [filters, debouncedSearch],
  )

  useEffect(() => {
    let active = true
    Promise.all([
      fetchAll('/programs/').catch(() => []),
      fetchAll('/projects/').catch(() => []),
      fetchAll('/packages/').catch(() => []),
      fetchAll('/crm/leads/').catch(() => []),
    ]).then(([programList, projectList, packageList, leadList]) => {
      if (!active) return
      setPrograms(programList)
      setProjects(projectList)
      setPackages(packageList)
      setLeads(leadList)
    })
    return () => { active = false }
  }, [])

  useEffect(() => {
    let active = true
    const seq = requestSeq.current + 1
    requestSeq.current = seq
    setLoading(true)
    setError('')
    Promise.all([
      api.get('/sites/map/', { params }),
      fetchAll('/sites/', params),
    ])
      .then(([mapResponse, siteList]) => {
        if (!active || seq !== requestSeq.current) return
        const nextMap = mapResponse.data || EMPTY_MAP
        setMapData(nextMap)
        setSites(siteList)
        const names = (nextMap.by_province || []).map((row) => row.province).filter(Boolean)
        setProvinceOptions((previous) => {
          const merged = new Set([...previous, ...names])
          return Array.from(merged).sort((a, b) => a.localeCompare(b, 'fa'))
        })
      })
      .catch((err) => {
        if (!active || seq !== requestSeq.current) return
        setError(flattenErrors(err))
      })
      .finally(() => {
        if (active && seq === requestSeq.current) setLoading(false)
      })
    return () => { active = false }
  }, [params, refreshKey])

  function setFilter(key, value) {
    setFilters((previous) => ({ ...previous, [key]: value }))
  }

  function resetFilters() {
    setFilters(EMPTY_FILTERS)
  }

  function openCreate() {
    const defaultProgram = programs.length ? String(programs[0].id) : ''
    setEditingSite(null)
    setForm({ ...EMPTY_FORM, program: defaultProgram })
    setFormError('')
    setModalOpen(true)
  }

  function openEdit(site) {
    setEditingSite(site)
    setForm({
      program: site.program ? String(site.program) : '',
      package: site.package ? String(site.package) : '',
      lead: site.lead ? String(site.lead) : '',
      name: site.name || '',
      province: site.province || '',
      city: site.city || '',
      address: site.address || '',
      latitude: site.latitude ?? '',
      longitude: site.longitude ?? '',
      unit_count: String(site.unit_count ?? 1),
      capacity_per_unit_kw: site.capacity_per_unit_kw ?? '',
      installation_type: site.installation_type || '',
      status: site.status || 'planned',
    })
    setFormError('')
    setModalOpen(true)
  }

  function closeModal() {
    if (saving) return
    setModalOpen(false)
    setEditingSite(null)
    setFormError('')
  }

  function updateForm(key, value) {
    setForm((previous) => {
      const next = { ...previous, [key]: value }
      if (key === 'program') {
        const selectedPackage = packages.find(
          (item) => String(item.id) === String(previous.package),
        )
        if (selectedPackage && String(selectedPackage.program) !== String(value)) {
          next.package = ''
        }
      }
      return next
    })
  }

  const formPackages = useMemo(
    () => packages.filter((item) => String(item.program) === String(form.program)),
    [packages, form.program],
  )

  const previewCapacity = useMemo(() => {
    const units = Number(form.unit_count)
    const capacity = Number(form.capacity_per_unit_kw)
    if (!Number.isFinite(units) || !Number.isFinite(capacity)) return 0
    return Math.max(units, 0) * Math.max(capacity, 0)
  }, [form.unit_count, form.capacity_per_unit_kw])

  async function handleSubmit(event) {
    event.preventDefault()
    setFormError('')

    const province = form.province.trim()
    const city = form.city.trim()
    const unitCount = Number(form.unit_count)
    const capacity = Number(form.capacity_per_unit_kw)
    const latText = String(form.latitude ?? '').trim()
    const lngText = String(form.longitude ?? '').trim()

    if (!province || !city) {
      setFormError('استان و شهر الزامی است.')
      return
    }
    if (!Number.isInteger(unitCount) || unitCount < 1) {
      setFormError('تعداد واحد باید عددی صحیح و بزرگ‌تر از صفر باشد.')
      return
    }
    if (!String(form.capacity_per_unit_kw ?? '').trim() || !Number.isFinite(capacity) || capacity <= 0) {
      setFormError('ظرفیت هر واحد باید عددی بزرگ‌تر از صفر باشد.')
      return
    }
    if (!form.program && !form.lead) {
      setFormError('سایت باید به یک برنامه یا سرنخ متصل باشد.')
      return
    }
    if (form.package && !form.program) {
      setFormError('برای انتخاب بسته، ابتدا برنامه را انتخاب کنید.')
      return
    }
    if ((latText === '') !== (lngText === '')) {
      setFormError('عرض و طول جغرافیایی باید با هم ثبت شوند.')
      return
    }
    if (latText !== '') {
      const lat = Number(latText)
      const lng = Number(lngText)
      if (!Number.isFinite(lat) || !Number.isFinite(lng) || lat < -90 || lat > 90 || lng < -180 || lng > 180) {
        setFormError('مختصات جغرافیایی معتبر نیست.')
        return
      }
    }

    const payload = {
      program: form.program ? Number(form.program) : null,
      package: form.package ? Number(form.package) : null,
      lead: form.lead ? Number(form.lead) : null,
      name: form.name.trim(),
      province,
      city,
      address: form.address.trim(),
      latitude: latText === '' ? null : latText,
      longitude: lngText === '' ? null : lngText,
      unit_count: unitCount,
      capacity_per_unit_kw: String(form.capacity_per_unit_kw).trim(),
      installation_type: form.installation_type || '',
      status: form.status || 'planned',
    }

    setSaving(true)
    try {
      if (editingSite) {
        await api.patch(`/sites/${editingSite.id}/`, payload)
      } else {
        await api.post('/sites/', payload)
      }
      setModalOpen(false)
      setEditingSite(null)
      setRefreshKey((key) => key + 1)
    } catch (err) {
      setFormError(flattenErrors(err))
    } finally {
      setSaving(false)
    }
  }

  const filterActive = Object.values(filters).some((value) => value !== '')

  return (
    <div dir="rtl" className="space-y-4">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <span
            className="inline-flex h-10 w-10 items-center justify-center rounded-xl"
            style={{ background: 'var(--brand-soft)', color: 'var(--brand)' }}
          >
            <MapPin size={21} aria-hidden="true" />
          </span>
          <div>
            <h1 className="text-2xl font-extrabold" style={{ color: 'var(--text)' }}>
              نقشه و سایت‌ها
            </h1>
            <p className="text-xs" style={{ color: 'var(--text-muted)' }}>
              مدیریت یکپارچه سایت‌های خورشیدی، ظرفیت و موقعیت جغرافیایی
            </p>
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Link to="/programs" className="ui-btn ui-btn-ghost">
            <Layers size={16} aria-hidden="true" />
            برنامه‌ها و بسته‌ها
          </Link>
          <button
            type="button"
            className="ui-btn ui-btn-ghost"
            onClick={() => setRefreshKey((key) => key + 1)}
            disabled={loading}
          >
            <RefreshCw size={16} className={loading ? 'animate-spin' : ''} aria-hidden="true" />
            بروزرسانی
          </button>
          {canEdit && (
            <button type="button" className="ui-btn ui-btn-primary" onClick={openCreate}>
              <Plus size={16} aria-hidden="true" />
              ثبت سایت جدید
            </button>
          )}
        </div>
      </header>

      <section className="grid grid-cols-2 gap-3 xl:grid-cols-4">
        <KpiCard
          label="سایت‌های دارای موقعیت"
          value={formatKwh(mapData.count)}
          icon={MapPin}
          hint="قابل نمایش روی نقشه"
        />
        <KpiCard
          label="کل سایت‌های فیلترشده"
          value={formatKwh(mapData.total_count ?? mapData.count)}
          icon={List}
          hint="شامل سایت‌های بدون مختصات"
        />
        <KpiCard
          label="ظرفیت کل"
          value={`${formatCapacityMw(mapData.total_capacity_kw)} MW`}
          icon={Zap}
          hint={`${formatKwh(mapData.total_capacity_kw)} kW`}
        />
        <KpiCard
          label="واحدهای نصب"
          value={formatKwh(mapData.total_units)}
          icon={Layers}
          hint={`${formatKwh(mapData.unmapped_count)} سایت بدون موقعیت`}
        />
      </section>

      <section className="rounded-2xl p-4 shadow-sm" style={CARD_STYLE}>
        <div className="mb-3 flex items-center justify-between gap-2">
          <div className="flex items-center gap-2 text-sm font-bold" style={{ color: 'var(--text)' }}>
            <Search size={16} style={{ color: 'var(--brand)' }} aria-hidden="true" />
            فیلتر و جستجو
          </div>
          {filterActive && (
            <button type="button" className="text-xs ui-link" onClick={resetFilters}>
              حذف همه فیلترها
            </button>
          )}
        </div>
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4 xl:grid-cols-5">
          <Field label="جستجو">
            <input
              type="search"
              className="ui-input"
              style={INPUT_STYLE}
              placeholder="کد، نام، استان، شهر، برنامه..."
              value={filters.search}
              onChange={(event) => setFilter('search', event.target.value)}
            />
          </Field>
          <Field label="استان">
            <select
              className="ui-input"
              style={INPUT_STYLE}
              value={filters.province}
              onChange={(event) => setFilter('province', event.target.value)}
            >
              <option value="">همه استان‌ها</option>
              {provinceOptions.map((province) => (
                <option key={province} value={province}>{province}</option>
              ))}
            </select>
          </Field>
          <Field label="مقیاس ظرفیت">
            <select
              className="ui-input"
              style={INPUT_STYLE}
              value={filters.scale}
              onChange={(event) => setFilter('scale', event.target.value)}
            >
              <option value="">همه مقیاس‌ها</option>
              {Object.entries(SCALE_LABELS).map(([value, label]) => (
                <option key={value} value={value}>{label}</option>
              ))}
            </select>
          </Field>
          <Field label="وضعیت">
            <select
              className="ui-input"
              style={INPUT_STYLE}
              value={filters.status}
              onChange={(event) => setFilter('status', event.target.value)}
            >
              <option value="">همه وضعیت‌ها</option>
              {Object.entries(STATUS_LABELS).map(([value, label]) => (
                <option key={value} value={value}>{label}</option>
              ))}
            </select>
          </Field>
          <Field label="نوع نصب">
            <select
              className="ui-input"
              style={INPUT_STYLE}
              value={filters.installation_type}
              onChange={(event) => setFilter('installation_type', event.target.value)}
            >
              <option value="">همه انواع</option>
              {Object.entries(INSTALLATION_LABELS).map(([value, label]) => (
                <option key={value} value={value}>{label}</option>
              ))}
            </select>
          </Field>
          <Field label="حداقل ظرفیت (kW)">
            <input
              type="number"
              min="0"
              step="any"
              dir="ltr"
              className="ui-input"
              style={INPUT_STYLE}
              placeholder="مثلاً 1000"
              value={filters.min_capacity}
              onChange={(event) => setFilter('min_capacity', event.target.value)}
            />
          </Field>
          <Field label="حداکثر ظرفیت (kW)">
            <input
              type="number"
              min="0"
              step="any"
              dir="ltr"
              className="ui-input"
              style={INPUT_STYLE}
              placeholder="مثلاً 30000"
              value={filters.max_capacity}
              onChange={(event) => setFilter('max_capacity', event.target.value)}
            />
          </Field>
          <Field label="برنامه">
            <select
              className="ui-input"
              style={INPUT_STYLE}
              value={filters.program}
              onChange={(event) => setFilter('program', event.target.value)}
            >
              <option value="">همه برنامه‌ها</option>
              {programs.map((program) => (
                <option key={program.id} value={program.id}>
                  {program.code} — {program.name}
                </option>
              ))}
            </select>
          </Field>
          <Field label="پروژه">
            <select
              className="ui-input"
              style={INPUT_STYLE}
              value={filters.project}
              onChange={(event) => setFilter('project', event.target.value)}
            >
              <option value="">همه پروژه‌ها</option>
              {projects.map((project) => (
                <option key={project.id} value={project.code}>
                  {project.code} — {project.name}
                </option>
              ))}
            </select>
          </Field>
        </div>
      </section>

      <section className="rounded-2xl p-4 shadow-sm" style={CARD_STYLE}>
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setView('map')}
              aria-pressed={view === 'map'}
              className={view === 'map' ? 'ui-btn ui-btn-subtle' : 'ui-btn ui-btn-ghost'}
            >
              <MapIcon size={16} aria-hidden="true" />
              نمایش نقشه
            </button>
            <button
              type="button"
              onClick={() => setView('list')}
              aria-pressed={view === 'list'}
              className={view === 'list' ? 'ui-btn ui-btn-subtle' : 'ui-btn ui-btn-ghost'}
            >
              <List size={16} aria-hidden="true" />
              فهرست سایت‌ها
              <span className="text-[11px] opacity-80">({formatKwh(sites.length)})</span>
            </button>
          </div>
          {mapData.unmapped_count > 0 && (
            <span
              className="inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs"
              style={{ background: 'var(--brand-soft)', color: 'var(--brand)' }}
            >
              <AlertTriangle size={14} aria-hidden="true" />
              {formatKwh(mapData.unmapped_count)} سایت بدون مختصات در نقشه نمایش داده نمی‌شود
            </span>
          )}
        </div>

        {loading ? (
          <div className="flex min-h-[320px] items-center justify-center text-sm" style={{ color: 'var(--text-muted)' }}>
            در حال بارگذاری نقشه و سایت‌ها...
          </div>
        ) : error ? (
          <div
            className="rounded-xl p-4 text-sm"
            style={{ background: 'rgba(220,38,38,0.1)', color: 'var(--danger)' }}
          >
            {error}
          </div>
        ) : view === 'map' ? (
          <SitesMap sites={mapData.features} onSelect={setSelectedId} />
        ) : sites.length === 0 ? (
          <div className="flex min-h-[220px] items-center justify-center text-sm" style={{ color: 'var(--text-muted)' }}>
            سایتی با این فیلترها ثبت نشده است.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead style={{ background: 'var(--surface-alt)', borderBottom: '1px solid var(--border)' }}>
                <tr>
                  <th className="px-3 py-3 text-right">کد</th>
                  <th className="px-3 py-3 text-right">نام سایت</th>
                  <th className="px-3 py-3 text-right">استان / شهر</th>
                  <th className="px-3 py-3 text-right">برنامه / بسته</th>
                  <th className="px-3 py-3 text-right">ظرفیت کل</th>
                  <th className="px-3 py-3 text-right">واحد</th>
                  <th className="px-3 py-3 text-right">مقیاس</th>
                  <th className="px-3 py-3 text-right">وضعیت</th>
                  <th className="px-3 py-3 text-right">مختصات</th>
                  {canEdit && <th className="px-3 py-3 text-right">عملیات</th>}
                </tr>
              </thead>
              <tbody>
                {sites.map((site) => {
                  const mapped = site.latitude !== null && site.longitude !== null
                  return (
                    <tr
                      key={site.id}
                      onClick={() => setSelectedId(site.id)}
                      className="cursor-default"
                      style={{
                        borderBottom: '1px solid var(--border)',
                        background: selectedId === site.id ? 'var(--brand-soft)' : undefined,
                      }}
                    >
                      <td className="whitespace-nowrap px-3 py-3 font-mono text-xs" dir="ltr" style={{ color: 'var(--text-muted)' }}>
                        {site.code}
                      </td>
                      <td className="px-3 py-3 font-medium" style={{ color: 'var(--text)' }}>
                        {site.name || '—'}
                        {site.address && (
                          <span className="mt-0.5 block text-xs" style={{ color: 'var(--text-muted)' }}>
                            {site.address}
                          </span>
                        )}
                      </td>
                      <td className="whitespace-nowrap px-3 py-3">
                        {site.province}
                        <span className="block text-xs" style={{ color: 'var(--text-muted)' }}>{site.city}</span>
                      </td>
                      <td className="px-3 py-3">
                        <span>{site.program_name || '—'}</span>
                        <span className="block text-xs" style={{ color: 'var(--text-muted)' }}>
                          {site.package_name || 'بدون بسته'}
                        </span>
                      </td>
                      <td className="whitespace-nowrap px-3 py-3 font-medium" dir="ltr">
                        {formatKwh(site.total_capacity_kw)} kW
                      </td>
                      <td className="px-3 py-3" dir="ltr">{formatKwh(site.unit_count)}</td>
                      <td className="whitespace-nowrap px-3 py-3 text-xs">
                        {SCALE_LABELS[site.scale_band] || site.scale_band}
                      </td>
                      <td className="whitespace-nowrap px-3 py-3">
                        <span className={`ui-chip ${STATUS_STYLES[site.status] || ''}`}>
                          {STATUS_LABELS[site.status] || site.status}
                        </span>
                      </td>
                      <td className="whitespace-nowrap px-3 py-3 text-xs" dir="ltr" style={{ color: 'var(--text-muted)' }}>
                        {mapped
                          ? `${Number(site.latitude).toFixed(4)}, ${Number(site.longitude).toFixed(4)}`
                          : 'ثبت نشده'}
                      </td>
                      {canEdit && (
                        <td className="whitespace-nowrap px-3 py-3">
                          <button
                            type="button"
                            className="ui-btn ui-btn-ghost !min-h-0 !px-2.5 !py-1.5 text-xs"
                            onClick={(event) => {
                              event.stopPropagation()
                              openEdit(site)
                            }}
                          >
                            <Pencil size={13} aria-hidden="true" />
                            ویرایش
                          </button>
                        </td>
                      )}
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {modalOpen && (
        <div
          className="fixed inset-0 z-[1000] flex items-start justify-center overflow-y-auto bg-black/50 p-3 sm:p-6"
          role="dialog"
          aria-modal="true"
          aria-label={editingSite ? 'ویرایش سایت' : 'ثبت سایت جدید'}
          onMouseDown={(event) => {
            if (event.target === event.currentTarget) closeModal()
          }}
        >
          <div
            className="my-2 w-full max-w-3xl rounded-2xl shadow-2xl"
            style={{ background: 'var(--surface)', border: '1px solid var(--border)' }}
          >
            <div
              className="flex items-center justify-between gap-3 px-4 py-3 sm:px-5"
              style={{ borderBottom: '1px solid var(--border)' }}
            >
              <div>
                <h2 className="text-lg font-bold" style={{ color: 'var(--text)' }}>
                  {editingSite ? 'ویرایش سایت' : 'ثبت سایت جدید'}
                </h2>
                {editingSite && (
                  <span className="font-mono text-xs" dir="ltr" style={{ color: 'var(--text-muted)' }}>
                    {editingSite.code}
                  </span>
                )}
              </div>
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

            <form onSubmit={handleSubmit} className="space-y-4 p-4 sm:p-5">
              {formError && (
                <div
                  className="rounded-xl p-3 text-sm"
                  style={{ background: 'rgba(220,38,38,0.1)', color: 'var(--danger)' }}
                  role="alert"
                >
                  {formError}
                </div>
              )}

              <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
                <Field label="برنامه (پس از قرارداد)">
                  <select
                    className="ui-input"
                    style={INPUT_STYLE}
                    value={form.program}
                    onChange={(event) => updateForm('program', event.target.value)}
                  >
                    <option value="">بدون برنامه (سایت مرتبط با سرنخ)</option>
                    {programs.map((program) => (
                      <option key={program.id} value={program.id}>
                        {program.code} — {program.name}
                      </option>
                    ))}
                  </select>
                </Field>
                <Field label="بسته / گروه استانی">
                  <select
                    className="ui-input"
                    style={INPUT_STYLE}
                    value={form.package}
                    onChange={(event) => updateForm('package', event.target.value)}
                    disabled={!form.program}
                  >
                    <option value="">بدون بسته</option>
                    {formPackages.map((item) => (
                      <option key={item.id} value={item.id}>
                        {item.name}{item.province ? ` — ${item.province}` : ''}
                      </option>
                    ))}
                  </select>
                </Field>
                <Field label="سرنخ (اختیاری، پیش از قرارداد)">
                  <select
                    className="ui-input"
                    style={INPUT_STYLE}
                    value={form.lead}
                    onChange={(event) => updateForm('lead', event.target.value)}
                  >
                    <option value="">بدون سرنخ</option>
                    {leads.map((lead) => (
                      <option key={lead.id} value={lead.id}>
                        {lead.code ? `${lead.code} — ` : ''}{lead.title}
                      </option>
                    ))}
                  </select>
                </Field>
              </div>

              <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
                <Field label="نام سایت">
                  <input
                    type="text"
                    className="ui-input"
                    style={INPUT_STYLE}
                    placeholder="در صورت خالی بودن از استان/شهر ساخته می‌شود"
                    value={form.name}
                    onChange={(event) => updateForm('name', event.target.value)}
                  />
                </Field>
                <Field label="استان *">
                  <input
                    type="text"
                    className="ui-input"
                    style={INPUT_STYLE}
                    list="site-provinces-list"
                    value={form.province}
                    onChange={(event) => updateForm('province', event.target.value)}
                    required
                  />
                  <datalist id="site-provinces-list">
                    {provinceOptions.map((province) => (
                      <option key={province} value={province} />
                    ))}
                  </datalist>
                </Field>
                <Field label="شهر *">
                  <input
                    type="text"
                    className="ui-input"
                    style={INPUT_STYLE}
                    value={form.city}
                    onChange={(event) => updateForm('city', event.target.value)}
                    required
                  />
                </Field>
              </div>

              <Field label="آدرس">
                <input
                  type="text"
                  className="ui-input"
                  style={INPUT_STYLE}
                  value={form.address}
                  onChange={(event) => updateForm('address', event.target.value)}
                />
              </Field>

              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
                <Field label="تعداد واحد *">
                  <input
                    type="number"
                    min="1"
                    step="1"
                    dir="ltr"
                    className="ui-input"
                    style={INPUT_STYLE}
                    value={form.unit_count}
                    onChange={(event) => updateForm('unit_count', event.target.value)}
                    required
                  />
                </Field>
                <Field label="ظرفیت هر واحد (kW) *">
                  <input
                    type="number"
                    min="0.01"
                    step="any"
                    dir="ltr"
                    className="ui-input"
                    style={INPUT_STYLE}
                    value={form.capacity_per_unit_kw}
                    onChange={(event) => updateForm('capacity_per_unit_kw', event.target.value)}
                    required
                  />
                </Field>
                <Field label="نوع نصب">
                  <select
                    className="ui-input"
                    style={INPUT_STYLE}
                    value={form.installation_type}
                    onChange={(event) => updateForm('installation_type', event.target.value)}
                  >
                    <option value="">نامشخص</option>
                    {Object.entries(INSTALLATION_LABELS).map(([value, label]) => (
                      <option key={value} value={value}>{label}</option>
                    ))}
                  </select>
                </Field>
                <Field label="وضعیت">
                  <select
                    className="ui-input"
                    style={INPUT_STYLE}
                    value={form.status}
                    onChange={(event) => updateForm('status', event.target.value)}
                  >
                    {Object.entries(STATUS_LABELS).map(([value, label]) => (
                      <option key={value} value={value}>{label}</option>
                    ))}
                  </select>
                </Field>
              </div>

              <div
                className="flex flex-wrap items-center justify-between gap-2 rounded-xl px-3 py-2 text-xs"
                style={{ background: 'var(--surface-alt)', color: 'var(--text-muted)' }}
              >
                <span>ظرفیت کل محاسبه‌شده:</span>
                <span className="font-bold" dir="ltr" style={{ color: 'var(--brand)' }}>
                  {formatKwh(previewCapacity)} kW ({formatCapacityMw(previewCapacity)} MW)
                </span>
              </div>

              <div>
                <div className="mb-1 text-xs font-medium" style={{ color: 'var(--text-muted)' }}>
                  موقعیت جغرافیایی
                </div>
                <LocationPicker
                  latitude={form.latitude}
                  longitude={form.longitude}
                  onChange={(latitude, longitude) => {
                    setForm((previous) => ({ ...previous, latitude, longitude }))
                  }}
                />
              </div>

              <div
                className="flex flex-wrap items-center justify-end gap-2 pt-2"
                style={{ borderTop: '1px solid var(--border)' }}
              >
                <button type="button" className="ui-btn ui-btn-ghost" onClick={closeModal} disabled={saving}>
                  انصراف
                </button>
                <button type="submit" className="ui-btn ui-btn-primary" disabled={saving}>
                  {saving ? 'در حال ذخیره...' : editingSite ? 'ذخیره تغییرات' : 'ثبت سایت'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
