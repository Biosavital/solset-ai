import { useCallback, useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import {
  ArrowRight,
  FileSignature,
  MapPin,
  Package,
  Pencil,
  Plus,
  Trash2,
} from 'lucide-react'
import api from '../../api/client'
import { fetchAll } from '../../lib/fetchAll'
import { useAuth } from '../../context/AuthContext'
import { faNum, formatDateTime } from '../../lib/format'
import {
  CONTRACT_STATUS_LABELS,
  CONTRACT_STATUS_STYLES,
  canWriteCommercial,
  flattenErrors,
  formatDate,
  formatMoneyValue,
  formatNumber,
} from '../../lib/commercial'
import ContractTransitionBar from '../../components/commercial/ContractTransitionBar'
import Modal from '../../components/engineering/Modal'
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

const EMPTY_PACKAGE_FORM = {
  package: '',
  name: '',
  quantity: '1',
  unit_price: '',
  total: '',
  notes: '',
}

const EMPTY_SITE_FORM = {
  site: '',
  name: '',
  address: '',
  capacity_kw: '',
  notes: '',
}

function MetaItem({ label, children }) {
  return (
    <div>
      <div className="text-[11px]" style={{ color: 'var(--text-muted)' }}>{label}</div>
      <div className="text-xs mt-0.5" style={{ color: 'var(--text)' }}>{children}</div>
    </div>
  )
}

function validateNonNegative(values) {
  for (const [value, label] of values) {
    const raw = String(value ?? '').trim()
    if (raw === '') continue
    if (Number.isNaN(Number(raw))) return `${label} باید عدد معتبر باشد.`
    if (Number(raw) < 0) return `${label} نباید منفی باشد.`
  }
  return ''
}

function packageOptionLabel(item) {
  return `${item.name || ''}${item.province ? ` — ${item.province}` : ''}`.trim() || `بسته #${item.id}`
}

function siteOptionLabel(item) {
  return `${item.code || ''} — ${item.name || item.province || ''}`.replace(/^ — /, '') || `سایت #${item.id}`
}

export default function ContractDetailPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const { user } = useAuth()
  const canWrite = canWriteCommercial(user)

  const [contract, setContract] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [actionError, setActionError] = useState('')
  const [busyKey, setBusyKey] = useState('')
  const [editOpen, setEditOpen] = useState(false)

  const [catalogPackages, setCatalogPackages] = useState(null)
  const [catalogSites, setCatalogSites] = useState(null)

  const [pkgModal, setPkgModal] = useState({ open: false, row: null })
  const [pkgForm, setPkgForm] = useState(EMPTY_PACKAGE_FORM)
  const [pkgSaving, setPkgSaving] = useState(false)
  const [pkgError, setPkgError] = useState('')

  const [siteModal, setSiteModal] = useState({ open: false, row: null })
  const [siteForm, setSiteForm] = useState(EMPTY_SITE_FORM)
  const [siteSaving, setSiteSaving] = useState(false)
  const [siteError, setSiteError] = useState('')

  const load = useCallback(async (silent = false) => {
    if (!silent) setLoading(true)
    setError('')
    try {
      const { data } = await api.get(`/commercial/contracts/${id}/`)
      setContract(data)
    } catch (err) {
      if (err.response?.status === 404) {
        setError('قرارداد یافت نشد.')
      } else {
        setError(flattenErrors(err, 'خطا در دریافت اطلاعات قرارداد.'))
      }
      setContract(null)
    } finally {
      setLoading(false)
    }
  }, [id])

  useEffect(() => {
    load()
  }, [load])

  if (loading && !contract) {
    return (
      <div dir="rtl" className="p-8 text-center text-sm" style={{ color: 'var(--text-muted)' }}>
        در حال بارگذاری...
      </div>
    )
  }

  if (error && !contract) {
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

  if (!contract) return null

  const canEdit = Boolean(contract.can_edit) && canWrite
  const canDelete = canWrite && contract.status === 'draft'
  const packages = Array.isArray(contract.packages) ? contract.packages : []
  const sites = Array.isArray(contract.sites) ? contract.sites : []

  async function handleTransition(target) {
    if (target === 'cancelled' || target === 'closed') {
      const label = CONTRACT_STATUS_LABELS[target] || target
      if (!window.confirm(`وضعیت قرارداد به «${label}» تغییر کند؟ این اقدام قابل بازگشت نیست.`)) return
    }
    setBusyKey(`transition-${target}`)
    setActionError('')
    setNotice('')
    try {
      await api.post(`/commercial/contracts/${id}/transition/`, { to_status: target })
      setNotice(`وضعیت قرارداد به «${CONTRACT_STATUS_LABELS[target] || target}» تغییر کرد.`)
      await load(true)
    } catch (err) {
      setActionError(flattenErrors(err, 'خطا در تغییر وضعیت قرارداد.'))
    } finally {
      setBusyKey('')
    }
  }

  async function handleDeleteContract() {
    if (!window.confirm('این قرارداد پیش‌نویس حذف شود؟')) return
    setBusyKey('delete-contract')
    setActionError('')
    try {
      await api.delete(`/commercial/contracts/${id}/`)
      navigate('/commercial')
    } catch (err) {
      setActionError(flattenErrors(err, 'خطا در حذف قرارداد.'))
    } finally {
      setBusyKey('')
    }
  }

  function openPackageModal(row) {
    setPkgError('')
    setPkgModal({ open: true, row: row || null })
    if (row) {
      setPkgForm({
        package: row.package ? String(row.package) : '',
        name: row.name || '',
        quantity: row.quantity !== undefined && row.quantity !== null ? String(row.quantity) : '1',
        unit_price: row.unit_price !== undefined && row.unit_price !== null ? String(row.unit_price) : '',
        total: row.total !== undefined && row.total !== null ? String(row.total) : '',
        notes: row.notes || '',
      })
    } else {
      setPkgForm(EMPTY_PACKAGE_FORM)
    }
    if (catalogPackages === null) {
      fetchAll('/packages/')
        .then((rows) => setCatalogPackages(rows))
        .catch(() => setCatalogPackages([]))
    }
  }

  async function savePackage(event) {
    event.preventDefault()
    setPkgError('')
    const editing = pkgModal.row
    const name = pkgForm.name.trim()
    if (editing && !name) {
      setPkgError('نام بسته قرارداد الزامی است.')
      return
    }
    if (!editing && !pkgForm.package && !name) {
      setPkgError('نام بسته یا انتخاب بسته از کاتالوگ الزامی است.')
      return
    }
    const invalid = validateNonNegative([
      [pkgForm.quantity, 'تعداد'],
      [pkgForm.unit_price, 'قیمت واحد'],
      [pkgForm.total, 'مبلغ کل'],
    ])
    if (invalid) {
      setPkgError(invalid)
      return
    }
    const payload = {
      package: pkgForm.package ? Number(pkgForm.package) : null,
      name,
      quantity: String(pkgForm.quantity ?? '').trim() || '0',
      unit_price: String(pkgForm.unit_price ?? '').trim() || '0',
      notes: pkgForm.notes,
    }
    const total = String(pkgForm.total ?? '').trim()
    if (total !== '') payload.total = total
    setPkgSaving(true)
    try {
      if (editing) {
        await api.patch(`/commercial/contracts/${id}/packages/${editing.id}/`, payload)
        setNotice('بسته قرارداد به‌روزرسانی شد.')
      } else {
        await api.post(`/commercial/contracts/${id}/packages/`, payload)
        setNotice('بسته قرارداد افزوده شد.')
      }
      setPkgModal({ open: false, row: null })
      await load(true)
    } catch (err) {
      setPkgError(flattenErrors(err, 'خطا در ذخیره بسته قرارداد.'))
    } finally {
      setPkgSaving(false)
    }
  }

  async function deletePackage(row) {
    if (!window.confirm(`بسته «${row.name}» حذف شود؟`)) return
    setBusyKey(`package-${row.id}`)
    setActionError('')
    setNotice('')
    try {
      await api.delete(`/commercial/contracts/${id}/packages/${row.id}/`)
      setNotice('بسته قرارداد حذف شد.')
      await load(true)
    } catch (err) {
      setActionError(flattenErrors(err, 'خطا در حذف بسته قرارداد.'))
    } finally {
      setBusyKey('')
    }
  }

  function openSiteModal(row) {
    setSiteError('')
    setSiteModal({ open: true, row: row || null })
    if (row) {
      setSiteForm({
        site: row.site ? String(row.site) : '',
        name: row.name || '',
        address: row.address || '',
        capacity_kw: row.capacity_kw !== undefined && row.capacity_kw !== null ? String(row.capacity_kw) : '',
        notes: row.notes || '',
      })
    } else {
      setSiteForm(EMPTY_SITE_FORM)
    }
    if (catalogSites === null) {
      fetchAll('/sites/')
        .then((rows) => setCatalogSites(rows))
        .catch(() => setCatalogSites([]))
    }
  }

  async function saveSite(event) {
    event.preventDefault()
    setSiteError('')
    const editing = siteModal.row
    const name = siteForm.name.trim()
    if (editing && !name) {
      setSiteError('نام سایت قرارداد الزامی است.')
      return
    }
    if (!editing && !siteForm.site && !name) {
      setSiteError('نام سایت یا انتخاب سایت از کاتالوگ الزامی است.')
      return
    }
    const invalid = validateNonNegative([[siteForm.capacity_kw, 'ظرفیت']])
    if (invalid) {
      setSiteError(invalid)
      return
    }
    const capacity = String(siteForm.capacity_kw ?? '').trim()
    const payload = {
      site: siteForm.site ? Number(siteForm.site) : null,
      name,
      address: siteForm.address,
      capacity_kw: capacity === '' ? null : capacity,
      notes: siteForm.notes,
    }
    setSiteSaving(true)
    try {
      if (editing) {
        await api.patch(`/commercial/contracts/${id}/sites/${editing.id}/`, payload)
        setNotice('سایت قرارداد به‌روزرسانی شد.')
      } else {
        await api.post(`/commercial/contracts/${id}/sites/`, payload)
        setNotice('سایت قرارداد افزوده شد.')
      }
      setSiteModal({ open: false, row: null })
      await load(true)
    } catch (err) {
      setSiteError(flattenErrors(err, 'خطا در ذخیره سایت قرارداد.'))
    } finally {
      setSiteSaving(false)
    }
  }

  async function deleteSite(row) {
    if (!window.confirm(`سایت «${row.name}» حذف شود؟`)) return
    setBusyKey(`site-${row.id}`)
    setActionError('')
    setNotice('')
    try {
      await api.delete(`/commercial/contracts/${id}/sites/${row.id}/`)
      setNotice('سایت قرارداد حذف شد.')
      await load(true)
    } catch (err) {
      setActionError(flattenErrors(err, 'خطا در حذف سایت قرارداد.'))
    } finally {
      setBusyKey('')
    }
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
              <FileSignature size={20} aria-hidden="true" />
              <span dir="ltr">{contract.contract_number}</span>
              <span className={`ui-chip ${CONTRACT_STATUS_STYLES[contract.status] || ''}`}>
                {CONTRACT_STATUS_LABELS[contract.status] || contract.status_display || contract.status}
              </span>
            </h1>
            <div className="text-[11px] mt-2 flex flex-wrap gap-x-4 gap-y-1" style={{ color: 'var(--text-muted)' }}>
              <span>ایجادکننده: {contract.created_by_name || '—'}</span>
              <span>تاریخ ایجاد: {formatDateTime(contract.created_at)}</span>
              {contract.proposal && (
                <Link to={`/commercial/proposals/${contract.proposal}`} className="ui-link">
                  پیشنهاد مرتبط: {contract.proposal_label || `PROP-${contract.proposal}`}
                </Link>
              )}
            </div>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            {canEdit && (
              <button
                type="button"
                className="ui-btn ui-btn-ghost"
                onClick={() => setEditOpen(true)}
                disabled={busyKey !== ''}
              >
                <Pencil size={15} aria-hidden="true" />
                ویرایش قرارداد
              </button>
            )}
            {canDelete && (
              <button
                type="button"
                className="ui-btn ui-btn-ghost"
                onClick={handleDeleteContract}
                disabled={busyKey !== ''}
                style={{ color: 'var(--danger)', borderColor: 'var(--danger)' }}
              >
                <Trash2 size={15} aria-hidden="true" />
                حذف
              </button>
            )}
          </div>
        </div>

        <div className="grid grid-cols-2 md:grid-cols-4 gap-3 rounded-lg p-3" style={{ background: 'var(--surface-alt)' }}>
          <MetaItem label="مبلغ کل">
            <span className="font-bold">{formatMoneyValue(contract.total_amount, contract.currency)}</span>
          </MetaItem>
          <MetaItem label="ارز">{contract.currency || '—'}</MetaItem>
          <MetaItem label="شروع اعتبار">{formatDate(contract.effective_from)}</MetaItem>
          <MetaItem label="پایان اعتبار">{formatDate(contract.effective_to)}</MetaItem>
          <MetaItem label="تاریخ امضا">{contract.signed_at ? formatDateTime(contract.signed_at) : '—'}</MetaItem>
          <MetaItem label="بسته‌ها">{faNum(packages.length)}</MetaItem>
          <MetaItem label="سایت‌ها">{faNum(sites.length)}</MetaItem>
          <MetaItem label="آخرین به‌روزرسانی">{formatDateTime(contract.updated_at)}</MetaItem>
        </div>

        {contract.notes && (
          <div>
            <div className="text-[11px] mb-1" style={{ color: 'var(--text-muted)' }}>یادداشت‌ها</div>
            <p className="text-xs whitespace-pre-wrap leading-6 rounded-lg p-3" style={{ background: 'var(--surface-alt)', color: 'var(--text)' }}>
              {contract.notes}
            </p>
          </div>
        )}

        <div className="pt-3" style={{ borderTop: '1px solid var(--border)' }}>
          <ContractTransitionBar
            transitions={Array.isArray(contract.available_transitions) ? contract.available_transitions : []}
            onTransition={handleTransition}
            busy={busyKey !== ''}
          />
          {!canEdit && canWrite && (contract.status === 'signed' || contract.status === 'closed' || contract.status === 'cancelled') && (
            <p className="text-[11px] mt-2" style={{ color: 'var(--text-muted)' }}>
              ویرایش قرارداد و بسته‌ها/سایت‌های آن فقط در وضعیت پیش‌نویس یا فعال مجاز است.
            </p>
          )}
        </div>
      </section>

      <section className="rounded-xl shadow-sm p-5 space-y-3" style={CARD_STYLE}>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-base font-bold flex items-center gap-2" style={{ color: 'var(--text)' }}>
            <Package size={17} aria-hidden="true" />
            بسته‌های قرارداد ({faNum(packages.length)})
          </h2>
          {canEdit && (
            <button type="button" className="ui-btn ui-btn-ghost min-h-9 py-1 px-3 text-xs" onClick={() => openPackageModal(null)}>
              <Plus size={14} aria-hidden="true" />
              افزودن بسته
            </button>
          )}
        </div>
        {packages.length === 0 ? (
          <p className="text-xs rounded-lg p-4 text-center" style={{ background: 'var(--surface-alt)', color: 'var(--text-muted)' }}>
            بسته‌ای برای این قرارداد ثبت نشده است.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs min-w-[720px]">
              <thead>
                <tr style={{ color: 'var(--text-muted)', borderBottom: '1px solid var(--border)' }}>
                  <th className="text-right py-2 px-2 font-medium">نام بسته</th>
                  <th className="text-right py-2 px-2 font-medium">بسته کاتالوگ</th>
                  <th className="text-right py-2 px-2 font-medium">تعداد</th>
                  <th className="text-right py-2 px-2 font-medium">قیمت واحد</th>
                  <th className="text-right py-2 px-2 font-medium">جمع</th>
                  <th className="text-right py-2 px-2 font-medium">یادداشت</th>
                  {canEdit && <th className="text-right py-2 px-2 font-medium"></th>}
                </tr>
              </thead>
              <tbody>
                {packages.map((row) => (
                  <tr key={row.id} style={{ borderBottom: '1px solid var(--border)', color: 'var(--text)' }}>
                    <td className="py-2 px-2 align-top font-medium">{row.name}</td>
                    <td className="py-2 px-2 align-top">
                      {row.package_label || <span style={{ color: 'var(--text-muted)' }}>بدون اتصال</span>}
                    </td>
                    <td className="py-2 px-2 align-top">{formatNumber(row.quantity)}</td>
                    <td className="py-2 px-2 align-top">{formatNumber(row.unit_price)}</td>
                    <td className="py-2 px-2 align-top font-medium">{formatNumber(row.total)}</td>
                    <td className="py-2 px-2 align-top text-[11px]" style={{ color: 'var(--text-muted)' }}>
                      {row.notes || '—'}
                    </td>
                    {canEdit && (
                      <td className="py-2 px-2 align-top text-left whitespace-nowrap">
                        <button
                          type="button"
                          className="ui-btn ui-btn-ghost min-h-8 py-1 px-2 text-[11px]"
                          onClick={() => openPackageModal(row)}
                          disabled={busyKey !== ''}
                        >
                          ویرایش
                        </button>
                        <button
                          type="button"
                          className="ui-btn ui-btn-ghost min-h-8 py-1 px-2 text-[11px] mr-1"
                          onClick={() => deletePackage(row)}
                          disabled={busyKey !== ''}
                          style={{ color: 'var(--danger)' }}
                        >
                          حذف
                        </button>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section className="rounded-xl shadow-sm p-5 space-y-3" style={CARD_STYLE}>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-base font-bold flex items-center gap-2" style={{ color: 'var(--text)' }}>
            <MapPin size={17} aria-hidden="true" />
            سایت‌های قرارداد ({faNum(sites.length)})
          </h2>
          {canEdit && (
            <button type="button" className="ui-btn ui-btn-ghost min-h-9 py-1 px-3 text-xs" onClick={() => openSiteModal(null)}>
              <Plus size={14} aria-hidden="true" />
              افزودن سایت
            </button>
          )}
        </div>
        {sites.length === 0 ? (
          <p className="text-xs rounded-lg p-4 text-center" style={{ background: 'var(--surface-alt)', color: 'var(--text-muted)' }}>
            سایتی برای این قرارداد ثبت نشده است.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs min-w-[720px]">
              <thead>
                <tr style={{ color: 'var(--text-muted)', borderBottom: '1px solid var(--border)' }}>
                  <th className="text-right py-2 px-2 font-medium">نام سایت</th>
                  <th className="text-right py-2 px-2 font-medium">سایت کاتالوگ</th>
                  <th className="text-right py-2 px-2 font-medium">نشانی</th>
                  <th className="text-right py-2 px-2 font-medium">ظرفیت (kW)</th>
                  <th className="text-right py-2 px-2 font-medium">یادداشت</th>
                  {canEdit && <th className="text-right py-2 px-2 font-medium"></th>}
                </tr>
              </thead>
              <tbody>
                {sites.map((row) => (
                  <tr key={row.id} style={{ borderBottom: '1px solid var(--border)', color: 'var(--text)' }}>
                    <td className="py-2 px-2 align-top font-medium">{row.name}</td>
                    <td className="py-2 px-2 align-top">
                      {row.site_label || <span style={{ color: 'var(--text-muted)' }}>بدون اتصال</span>}
                    </td>
                    <td className="py-2 px-2 align-top">{row.address || '—'}</td>
                    <td className="py-2 px-2 align-top">
                      {row.capacity_kw === null || row.capacity_kw === undefined || row.capacity_kw === ''
                        ? '—'
                        : formatNumber(row.capacity_kw)}
                    </td>
                    <td className="py-2 px-2 align-top text-[11px]" style={{ color: 'var(--text-muted)' }}>
                      {row.notes || '—'}
                    </td>
                    {canEdit && (
                      <td className="py-2 px-2 align-top text-left whitespace-nowrap">
                        <button
                          type="button"
                          className="ui-btn ui-btn-ghost min-h-8 py-1 px-2 text-[11px]"
                          onClick={() => openSiteModal(row)}
                          disabled={busyKey !== ''}
                        >
                          ویرایش
                        </button>
                        <button
                          type="button"
                          className="ui-btn ui-btn-ghost min-h-8 py-1 px-2 text-[11px] mr-1"
                          onClick={() => deleteSite(row)}
                          disabled={busyKey !== ''}
                          style={{ color: 'var(--danger)' }}
                        >
                          حذف
                        </button>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {editOpen && (
        <ContractForm
          mode="edit"
          contract={contract}
          onClose={() => setEditOpen(false)}
          onSaved={() => {
            setEditOpen(false)
            setNotice('قرارداد به‌روزرسانی شد.')
            load(true)
          }}
        />
      )}

      {pkgModal.open && (
        <Modal
          title={pkgModal.row ? 'ویرایش بسته قرارداد' : 'افزودن بسته به قرارداد'}
          subtitle="می‌توانید بسته را از کاتالوگ متصل کنید یا مقادیر را دستی ثبت نمایید؛ مقادیر ثبت‌شده مبنای قرارداد هستند."
          onClose={() => {
            if (!pkgSaving) setPkgModal({ open: false, row: null })
          }}
          size="md"
        >
          <form onSubmit={savePackage} className="space-y-3">
            <div>
              <label className="block text-xs mb-1" style={{ color: 'var(--text-muted)' }}>
                بسته کاتالوگ (اختیاری)
              </label>
              <select
                className="ui-input"
                style={INPUT_STYLE}
                value={pkgForm.package}
                onChange={(event) => {
                  const value = event.target.value
                  const picked = (catalogPackages || []).find((item) => String(item.id) === value)
                  setPkgForm({
                    ...pkgForm,
                    package: value,
                    name: pkgForm.name || (picked?.name || ''),
                  })
                }}
              >
                <option value="">
                  {catalogPackages === null ? 'در حال بارگذاری...' : 'بدون اتصال به کاتالوگ'}
                </option>
                {(catalogPackages || []).map((item) => (
                  <option key={item.id} value={String(item.id)}>
                    {packageOptionLabel(item)}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs mb-1" style={{ color: 'var(--text-muted)' }}>
                نام بسته {pkgForm.package ? '(خالی = نام بسته کاتالوگ)' : '*'}
              </label>
              <input
                type="text"
                className="ui-input"
                style={INPUT_STYLE}
                value={pkgForm.name}
                onChange={(event) => setPkgForm({ ...pkgForm, name: event.target.value })}
                placeholder="مثلاً بسته تجهیزات اصلی"
                maxLength={200}
              />
            </div>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
              <div>
                <label className="block text-xs mb-1" style={{ color: 'var(--text-muted)' }}>تعداد</label>
                <input
                  type="text"
                  inputMode="decimal"
                  dir="ltr"
                  className="ui-input text-left"
                  style={INPUT_STYLE}
                  value={pkgForm.quantity}
                  onChange={(event) => setPkgForm({ ...pkgForm, quantity: event.target.value })}
                />
              </div>
              <div>
                <label className="block text-xs mb-1" style={{ color: 'var(--text-muted)' }}>قیمت واحد</label>
                <input
                  type="text"
                  inputMode="decimal"
                  dir="ltr"
                  className="ui-input text-left"
                  style={INPUT_STYLE}
                  value={pkgForm.unit_price}
                  onChange={(event) => setPkgForm({ ...pkgForm, unit_price: event.target.value })}
                  placeholder="0"
                />
              </div>
              <div>
                <label className="block text-xs mb-1" style={{ color: 'var(--text-muted)' }}>جمع</label>
                <input
                  type="text"
                  inputMode="decimal"
                  dir="ltr"
                  className="ui-input text-left"
                  style={INPUT_STYLE}
                  value={pkgForm.total}
                  onChange={(event) => setPkgForm({ ...pkgForm, total: event.target.value })}
                  placeholder="خالی = محاسبه خودکار"
                />
              </div>
            </div>
            <div>
              <label className="block text-xs mb-1" style={{ color: 'var(--text-muted)' }}>یادداشت</label>
              <textarea
                rows={2}
                className="ui-input"
                style={INPUT_STYLE}
                value={pkgForm.notes}
                onChange={(event) => setPkgForm({ ...pkgForm, notes: event.target.value })}
              />
            </div>
            {pkgError && (
              <div className="rounded-lg p-3 text-xs" style={{ background: 'var(--danger-soft)', color: 'var(--danger)' }} role="alert">
                {pkgError}
              </div>
            )}
            <div className="flex justify-end gap-2 pt-1">
              <button
                type="button"
                className="ui-btn ui-btn-ghost"
                disabled={pkgSaving}
                onClick={() => setPkgModal({ open: false, row: null })}
              >
                انصراف
              </button>
              <button type="submit" className="ui-btn ui-btn-primary" disabled={pkgSaving}>
                {pkgSaving ? 'در حال ذخیره...' : pkgModal.row ? 'ذخیره تغییرات' : 'افزودن بسته'}
              </button>
            </div>
          </form>
        </Modal>
      )}

      {siteModal.open && (
        <Modal
          title={siteModal.row ? 'ویرایش سایت قرارداد' : 'افزودن سایت به قرارداد'}
          subtitle="می‌توانید سایت را از کاتالوگ متصل کنید یا مشخصات آن را دستی ثبت نمایید؛ مقادیر ثبت‌شده مبنای قرارداد هستند."
          onClose={() => {
            if (!siteSaving) setSiteModal({ open: false, row: null })
          }}
          size="md"
        >
          <form onSubmit={saveSite} className="space-y-3">
            <div>
              <label className="block text-xs mb-1" style={{ color: 'var(--text-muted)' }}>
                سایت کاتالوگ (اختیاری)
              </label>
              <select
                className="ui-input"
                style={INPUT_STYLE}
                value={siteForm.site}
                onChange={(event) => {
                  const value = event.target.value
                  const picked = (catalogSites || []).find((item) => String(item.id) === value)
                  setSiteForm({
                    ...siteForm,
                    site: value,
                    name: siteForm.name || (picked?.name || picked?.code || ''),
                    address: siteForm.address || (picked?.address || ''),
                  })
                }}
              >
                <option value="">
                  {catalogSites === null ? 'در حال بارگذاری...' : 'بدون اتصال به کاتالوگ'}
                </option>
                {(catalogSites || []).map((item) => (
                  <option key={item.id} value={String(item.id)}>
                    {siteOptionLabel(item)}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs mb-1" style={{ color: 'var(--text-muted)' }}>
                نام سایت {siteForm.site ? '(خالی = نام سایت کاتالوگ)' : '*'}
              </label>
              <input
                type="text"
                className="ui-input"
                style={INPUT_STYLE}
                value={siteForm.name}
                onChange={(event) => setSiteForm({ ...siteForm, name: event.target.value })}
                placeholder="مثلاً سایت تهران"
                maxLength={200}
              />
            </div>
            <div>
              <label className="block text-xs mb-1" style={{ color: 'var(--text-muted)' }}>نشانی</label>
              <input
                type="text"
                className="ui-input"
                style={INPUT_STYLE}
                value={siteForm.address}
                onChange={(event) => setSiteForm({ ...siteForm, address: event.target.value })}
                placeholder="استان، شهر، نشانی"
              />
            </div>
            <div>
              <label className="block text-xs mb-1" style={{ color: 'var(--text-muted)' }}>ظرفیت (کیلووات)</label>
              <input
                type="text"
                inputMode="decimal"
                dir="ltr"
                className="ui-input text-left"
                style={INPUT_STYLE}
                value={siteForm.capacity_kw}
                onChange={(event) => setSiteForm({ ...siteForm, capacity_kw: event.target.value })}
                placeholder="مثلاً 50"
              />
            </div>
            <div>
              <label className="block text-xs mb-1" style={{ color: 'var(--text-muted)' }}>یادداشت</label>
              <textarea
                rows={2}
                className="ui-input"
                style={INPUT_STYLE}
                value={siteForm.notes}
                onChange={(event) => setSiteForm({ ...siteForm, notes: event.target.value })}
              />
            </div>
            {siteError && (
              <div className="rounded-lg p-3 text-xs" style={{ background: 'var(--danger-soft)', color: 'var(--danger)' }} role="alert">
                {siteError}
              </div>
            )}
            <div className="flex justify-end gap-2 pt-1">
              <button
                type="button"
                className="ui-btn ui-btn-ghost"
                disabled={siteSaving}
                onClick={() => setSiteModal({ open: false, row: null })}
              >
                انصراف
              </button>
              <button type="submit" className="ui-btn ui-btn-primary" disabled={siteSaving}>
                {siteSaving ? 'در حال ذخیره...' : siteModal.row ? 'ذخیره تغییرات' : 'افزودن سایت'}
              </button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  )
}
