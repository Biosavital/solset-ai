import { useEffect, useMemo, useState } from 'react'
import api from '../api/client'
import { useAuth } from '../context/AuthContext'
import { useBrandingState } from '../hooks/useBranding'
import { useSearchParams } from 'react-router-dom'
import { ROLE_VIEW_META } from '../lib/roleViews'
import { can } from '../lib/permissions'

const ALL_TABS = [
  ['branding', 'برندینگ و موقعیت', 'can_manage_roles'],
  ['users', 'کاربران و دسترسی', 'can_manage_users'],
  ['roles', 'نقش‌ها و مجوزها', 'can_manage_roles'],
  ['invitations', 'دعوت‌ها', 'can_manage_users'],
  ['clients', 'کارفرماها', 'can_invite_client'],
  ['tenants', 'فضاهای کاری', 'superuser'],
  ['audit', 'لاگ‌های ممیزی', 'can_view_audit_log'],
]

const EMPTY_BRANDING = {
  name: '', logo_url: '', primary_color: '#7F1734', tagline: '',
  city: '', latitude: '', longitude: '', timezone: 'Asia/Tehran',
}

const TIMEZONES = ['Asia/Tehran', 'Asia/Dubai', 'Asia/Istanbul', 'UTC', 'Europe/Berlin', 'America/New_York']

const PERM_LABEL = {
  can_manage_roles: 'مدیریت نقش‌ها',
  can_invite_client: 'دعوت کارفرما',
  can_view_audit_log: 'مشاهده لاگ ممیزی',
}
const ACTION_LABEL = { login: 'ورود', create: 'ایجاد', update: 'ویرایش', delete: 'حذف' }
const CLASS_LABEL = { internal: 'داخلی', confidential: 'محرمانه', public: 'عمومی' }
const CLASS_STYLE = {
  internal: 'bg-blue-50 text-blue-700',
  confidential: 'bg-red-50 text-red-700',
  public: 'bg-green-50 text-green-700',
}

export default function Settings() {
  const { user } = useAuth()
  const [params, setParams] = useSearchParams()
  const [roles, setRoles] = useState([])
  const [users, setUsers] = useState([])
  const [invitations, setInvitations] = useState([])
  const [tenants, setTenants] = useState([])
  const [clients, setClients] = useState([])
  const [logs, setLogs] = useState([])
  const [auditClass, setAuditClass] = useState('all')
  const [msg, setMsg] = useState('')
  const [err, setErr] = useState('')
  const [newInvite, setNewInvite] = useState('')
  const [roleForm, setRoleForm] = useState(null)
  const brandingCtx = useBrandingState()
  const [brandForm, setBrandForm] = useState(EMPTY_BRANDING)
  const [savingBrand, setSavingBrand] = useState(false)
  const isSuper = !!user?.is_superuser

  const allowedTabs = ALL_TABS.filter(([, , perm]) =>
    perm === 'superuser' ? isSuper : can(user, perm)
  )
  const requestedTab = params.get('tab')
  const tab = allowedTabs.some(([k]) => k === requestedTab)
    ? requestedTab
    : (allowedTabs[0]?.[0] || '')

  useEffect(() => {
    const b = brandingCtx?.branding
    if (!b) return
    setBrandForm({
      name: b.name || '',
      logo_url: b.logo_url || '',
      primary_color: b.primary_color || '#7F1734',
      tagline: b.tagline || '',
      city: b.city || '',
      latitude: b.latitude ?? '',
      longitude: b.longitude ?? '',
      timezone: b.timezone || 'Asia/Tehran',
    })
  }, [brandingCtx?.branding])

  useEffect(() => {
    if (requestedTab && !allowedTabs.some(([k]) => k === requestedTab) && allowedTabs.length) {
      setParams({ tab: allowedTabs[0][0] }, { replace: true })
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [requestedTab])

  const load = () => {
    const jobs = []
    const grab = (url, setter) => {
      jobs.push(
        api.get(url)
          .then((res) => setter(res.data.results ?? res.data))
          .catch(() => {})
      )
    }
    if (can(user, 'can_manage_roles')) grab('/roles/', setRoles)
    if (can(user, 'can_manage_users')) {
      grab('/team/members/', setUsers)
      grab('/invitations/', setInvitations)
    }
    if (isSuper) grab('/tenants/', setTenants)
    if (can(user, 'can_invite_client')) grab('/clients/', setClients)
    if (can(user, 'can_view_audit_log')) grab('/audit-logs/', setLogs)
    Promise.allSettled(jobs)
  }
  useEffect(load, []) // eslint-disable-line react-hooks/exhaustive-deps

  async function saveBranding(e) {
    e.preventDefault()
    setMsg('')
    setErr('')
    setSavingBrand(true)
    try {
      const payload = {
        logo_url: brandForm.logo_url.trim(),
        primary_color: brandForm.primary_color,
        tagline: brandForm.tagline.trim(),
        city: brandForm.city.trim(),
        timezone: brandForm.timezone || 'Asia/Tehran',
        latitude: brandForm.latitude === '' ? null : Number(brandForm.latitude),
        longitude: brandForm.longitude === '' ? null : Number(brandForm.longitude),
      }
      await api.patch('/tenant/branding/', payload)
      if (brandingCtx?.refresh) await brandingCtx.refresh()
      setMsg('برندینگ و موقعیت ذخیره شد')
    } catch (e2) {
      setErr(JSON.stringify(e2.response?.data || e2.message))
    } finally {
      setSavingBrand(false)
    }
  }

  const permKeys = useMemo(() => {
    const keys = new Set()
    roles.forEach((r) =>
      Object.keys(r).forEach((k) => {
        if (k.startsWith('can_')) keys.add(k)
      })
    )
    if (!keys.size) {
      ;['can_manage_roles', 'can_invite_client', 'can_view_audit_log'].forEach((k) => keys.add(k))
    }
    return [...keys]
  }, [roles])

  async function patchUser(u, data) {
    setMsg('')
    setErr('')
    try {
      await api.patch(`/team/members/${u.id}/`, data)
      setMsg('ذخیره شد')
      load()
    } catch (e) {
      setErr(JSON.stringify(e.response?.data || e.message))
    }
  }

  async function saveRole(e) {
    e.preventDefault()
    setMsg('')
    setErr('')
    try {
      const payload = { ...roleForm }
      delete payload.id
      if (roleForm.id) await api.patch(`/roles/${roleForm.id}/`, payload)
      else await api.post('/roles/', payload)
      setRoleForm(null)
      setMsg('نقش ذخیره شد')
      load()
    } catch (e) {
      setErr(JSON.stringify(e.response?.data || e.message))
    }
  }

  async function delRole(r) {
    if (!confirm(`حذف نقش «${r.name}»؟`)) return
    try {
      await api.delete(`/roles/${r.id}/`)
      load()
    } catch (e) {
      setErr(JSON.stringify(e.response?.data || e.message))
    }
  }

  async function invite(e) {
    e.preventDefault()
    setMsg('')
    setErr('')
    try {
      await api.post('/invitations/', { email: newInvite })
      setNewInvite('')
      setMsg('دعوت ارسال شد')
      load()
    } catch (e) {
      setErr(JSON.stringify(e.response?.data || e.message))
    }
  }

  if (!allowedTabs.length) {
    return (
      <div className="ui-card p-8 text-center max-w-md mx-auto">
        <h1 className="text-lg font-bold mb-2" style={{ color: 'var(--text)' }}>دسترسی محدود</h1>
        <p className="text-sm" style={{ color: 'var(--text-muted)' }}>
          شما به بخش تنظیمات دسترسی ندارید. برای دریافت دسترسی با مدیر فضای کاری تماس بگیرید.
        </p>
      </div>
    )
  }

  const card = { background: 'var(--surface)', borderRadius: '1rem', border: '1px solid var(--border)' }
  const th = 'px-3 py-2 text-right text-xs font-medium'
  const td = 'px-3 py-2 text-sm'
  const labelCls = 'block text-xs mb-1 font-medium'

  return (
    <div className="space-y-4">
      <header className="flex items-center justify-between gap-3 flex-wrap">
        <div>
          <h1 className="text-xl font-bold" style={{ color: 'var(--text)' }}>
            تنظیمات و سطوح دسترسی
          </h1>
          <p className="text-xs mt-1" style={{ color: 'var(--text-muted)' }}>
            برندینگ، موقعیت سازمان، کاربران، نقش‌ها و لاگ‌های ممیزی
          </p>
        </div>
      </header>

      <div className="flex flex-wrap gap-2" role="tablist" aria-label="بخش‌های تنظیمات">
        {allowedTabs.map(([k, label]) => (
          <button
            key={k}
            type="button"
            role="tab"
            aria-selected={tab === k}
            onClick={() => setParams({ tab: k })}
            className={`ui-btn ${tab === k ? 'ui-btn-primary' : 'ui-btn-ghost'}`}
          >
            {label}
          </button>
        ))}
      </div>

      {msg && (
        <p role="status" className="text-sm rounded-lg px-3 py-2" style={{ background: 'var(--success-soft)', color: 'var(--success)' }}>
          {msg}
        </p>
      )}
      {err && (
        <p role="alert" className="text-sm rounded-lg px-3 py-2 break-all" style={{ background: 'var(--danger-soft)', color: 'var(--danger)' }}>
          {err}
        </p>
      )}

      {tab === 'branding' && (
        <form onSubmit={saveBranding} className="ui-card p-5 space-y-4">
          <div>
            <h2 className="font-bold" style={{ color: 'var(--text)' }}>برندینگ و موقعیت سازمان</h2>
            <p className="text-xs mt-1 leading-5" style={{ color: 'var(--text-muted)' }}>
              این اطلاعات در سربرگ، صفحه ورود، پورتال کارفرما و ویجت ساعت و آب‌وهوا استفاده می‌شود.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className={labelCls} style={{ color: 'var(--text-muted)' }}>نام فضای کاری</label>
              <input className="ui-input" value={brandForm.name} disabled readOnly />
            </div>
            <div>
              <label className={labelCls} style={{ color: 'var(--text-muted)' }}>شعار سازمان</label>
              <input
                className="ui-input"
                value={brandForm.tagline}
                onChange={(e) => setBrandForm((f) => ({ ...f, tagline: e.target.value }))}
                placeholder="مثلاً: تعهد، کیفیت، اعتماد"
              />
            </div>
            <div>
              <label className={labelCls} style={{ color: 'var(--text-muted)' }}>رنگ اصلی برند</label>
              <div className="flex items-center gap-2">
                <input
                  type="color"
                  aria-label="انتخاب رنگ برند"
                  value={brandForm.primary_color}
                  onChange={(e) => setBrandForm((f) => ({ ...f, primary_color: e.target.value }))}
                  className="w-11 h-11 rounded-lg cursor-pointer p-0.5"
                  style={{ background: 'var(--surface)', border: '1px solid var(--border)' }}
                />
                <input
                  className="ui-input font-mono"
                  dir="ltr"
                  value={brandForm.primary_color}
                  onChange={(e) => setBrandForm((f) => ({ ...f, primary_color: e.target.value }))}
                  pattern="^#[0-9a-fA-F]{6}$"
                  title="کد رنگ شش‌رقمی، مثلاً #7F1734"
                  required
                />
              </div>
            </div>
            <div>
              <label className={labelCls} style={{ color: 'var(--text-muted)' }}>آدرس لوگو (URL)</label>
              <input
                className="ui-input"
                dir="ltr"
                value={brandForm.logo_url}
                onChange={(e) => setBrandForm((f) => ({ ...f, logo_url: e.target.value }))}
                placeholder="https://example.com/logo.png"
              />
            </div>
          </div>

          <div className="pt-3" style={{ borderTop: '1px solid var(--border)' }}>
            <h3 className="font-bold text-sm mb-1" style={{ color: 'var(--text)' }}>موقعیت و منطقه زمانی</h3>
            <p className="text-xs mb-3 leading-5" style={{ color: 'var(--text-muted)' }}>
              ساعت داشبورد بر اساس منطقه زمانی و آب‌وهوا بر اساس مختصات جغرافیایی نمایش داده می‌شود.
              اگر مختصات خالی باشد، تهران به‌عنوان پیش‌فرض استفاده می‌شود.
            </p>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
              <div>
                <label className={labelCls} style={{ color: 'var(--text-muted)' }}>شهر</label>
                <input
                  className="ui-input"
                  value={brandForm.city}
                  onChange={(e) => setBrandForm((f) => ({ ...f, city: e.target.value }))}
                  placeholder="تهران"
                />
              </div>
              <div>
                <label className={labelCls} style={{ color: 'var(--text-muted)' }}>عرض جغرافیایی</label>
                <input
                  className="ui-input"
                  dir="ltr"
                  type="number"
                  step="any"
                  min="-90"
                  max="90"
                  value={brandForm.latitude}
                  onChange={(e) => setBrandForm((f) => ({ ...f, latitude: e.target.value }))}
                  placeholder="35.6892"
                />
              </div>
              <div>
                <label className={labelCls} style={{ color: 'var(--text-muted)' }}>طول جغرافیایی</label>
                <input
                  className="ui-input"
                  dir="ltr"
                  type="number"
                  step="any"
                  min="-180"
                  max="180"
                  value={brandForm.longitude}
                  onChange={(e) => setBrandForm((f) => ({ ...f, longitude: e.target.value }))}
                  placeholder="51.3890"
                />
              </div>
              <div>
                <label className={labelCls} style={{ color: 'var(--text-muted)' }}>منطقه زمانی</label>
                <select
                  className="ui-input"
                  dir="ltr"
                  value={brandForm.timezone}
                  onChange={(e) => setBrandForm((f) => ({ ...f, timezone: e.target.value }))}
                >
                  {TIMEZONES.map((tz) => (
                    <option key={tz} value={tz}>{tz}</option>
                  ))}
                </select>
              </div>
            </div>
          </div>

          <div className="flex items-center gap-3 flex-wrap">
            <button type="submit" className="ui-btn ui-btn-primary" disabled={savingBrand}>
              {savingBrand ? 'در حال ذخیره...' : 'ذخیره تغییرات'}
            </button>
            <span className="text-xs" style={{ color: 'var(--text-muted)' }}>
              پیش‌نمایش رنگ:
              <span
                className="inline-block w-5 h-5 rounded-md align-middle mr-1.5"
                style={{ background: brandForm.primary_color, border: '1px solid var(--border)' }}
                aria-hidden="true"
              />
            </span>
          </div>
        </form>
      )}

      {tab === 'users' && (
        <div className="overflow-x-auto shadow-sm" style={card}>
          <table className="w-full">
            <thead style={{ background: 'var(--surface-alt)' }}>
              <tr>
                <th className={th} style={{ color: 'var(--text-muted)' }}>ایمیل</th>
                <th className={th} style={{ color: 'var(--text-muted)' }}>نام</th>
                <th className={th} style={{ color: 'var(--text-muted)' }}>نقش (سطح دسترسی)</th>
                <th className={th} style={{ color: 'var(--text-muted)' }}>فعال</th>
              </tr>
            </thead>
            <tbody>
              {users.map((u) => (
                <tr key={u.id} style={{ borderTop: '1px solid var(--border)' }}>
                  <td className={td} dir="ltr" style={{ color: 'var(--text)' }}>{u.email}</td>
                  <td className={td} style={{ color: 'var(--text)' }}>{u.full_name || '—'}</td>
                  <td className={td}>
                    <select
                      value={u.role || ''}
                      onChange={(e) => patchUser(u, { role: e.target.value || null })}
                      className="border rounded-lg px-2 py-1 text-sm"
                      style={{
                        background: 'var(--surface)',
                        color: 'var(--text)',
                        borderColor: 'var(--border)',
                      }}
                    >
                      <option value="">— بدون نقش —</option>
                      {roles.map((r) => (
                        <option key={r.id} value={r.id}>{r.name}</option>
                      ))}
                    </select>
                  </td>
                  <td className={td}>
                    <input
                      type="checkbox"
                      checked={!!u.is_active}
                      onChange={(e) => patchUser(u, { is_active: e.target.checked })}
                    />
                  </td>
                </tr>
              ))}
              {users.length === 0 && (
                <tr><td className={td} colSpan={4}>کاربری نیست</td></tr>
              )}
            </tbody>
          </table>
        </div>
      )}

      {tab === 'roles' && (
        <div className="space-y-4">
          <button
            type="button"
            onClick={() => setRoleForm({ name: '', order: 0, home_view: 'general', description: '' })}
            className="ui-btn ui-btn-primary"
          >
            + نقش جدید
          </button>

          {roleForm && (
            <form onSubmit={saveRole} className="p-5 grid gap-3 shadow-sm" style={card}>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-sm mb-1" style={{ color: 'var(--text-muted)' }}>
                    نام نقش *
                  </label>
                  <input
                    required
                    value={roleForm.name}
                    onChange={(e) => setRoleForm((f) => ({ ...f, name: e.target.value }))}
                    className="w-full border rounded-lg px-3 py-2"
                    style={{
                      background: 'var(--surface)',
                      color: 'var(--text)',
                      borderColor: 'var(--border)',
                    }}
                  />
                </div>
                <div>
                  <label className="block text-sm mb-1" style={{ color: 'var(--text-muted)' }}>
                    ترتیب
                  </label>
                  <input
                    type="number"
                    value={roleForm.order ?? 0}
                    onChange={(e) => setRoleForm((f) => ({ ...f, order: Number(e.target.value) }))}
                    className="w-full border rounded-lg px-3 py-2"
                    dir="ltr"
                    style={{
                      background: 'var(--surface)',
                      color: 'var(--text)',
                      borderColor: 'var(--border)',
                    }}
                  />
                </div>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                <div>
                  <label className="block text-sm mb-1" style={{ color: 'var(--text-muted)' }}>
                    نمای پیش‌فرض داشبورد
                  </label>
                  <select
                    value={roleForm.home_view || 'general'}
                    onChange={(e) => setRoleForm((f) => ({ ...f, home_view: e.target.value }))}
                    className="ui-input"
                  >
                    {Object.entries(ROLE_VIEW_META).map(([key, meta]) => (
                      <option key={key} value={key}>{meta.label}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-sm mb-1" style={{ color: 'var(--text-muted)' }}>
                    توضیح نقش
                  </label>
                  <input
                    value={roleForm.description || ''}
                    onChange={(e) => setRoleForm((f) => ({ ...f, description: e.target.value }))}
                    className="ui-input"
                    placeholder="وظایف و مسئولیت‌های این نقش"
                  />
                </div>
              </div>
              <div className="flex flex-wrap gap-4">
                {permKeys.map((k) => (
                  <label key={k} className="flex items-center gap-2 text-sm" style={{ color: 'var(--text)' }}>
                    <input
                      type="checkbox"
                      checked={!!roleForm[k]}
                      onChange={(e) => setRoleForm((f) => ({ ...f, [k]: e.target.checked }))}
                    />
                    {PERM_LABEL[k] || k}
                  </label>
                ))}
              </div>
              <div className="flex gap-2">
                <button
                  type="submit"
                  className="px-5 py-2 rounded-lg text-white text-sm"
                  style={{ background: 'var(--brand)' }}
                >
                  ذخیره
                </button>
                <button
                  type="button"
                  onClick={() => setRoleForm(null)}
                  className="px-5 py-2 rounded-lg border text-sm"
                  style={{ borderColor: 'var(--border)', color: 'var(--text)' }}
                >
                  انصراف
                </button>
              </div>
            </form>
          )}

          <div className="overflow-x-auto shadow-sm" style={card}>
            <table className="w-full">
              <thead style={{ background: 'var(--surface-alt)' }}>
                <tr>
                  <th className={th} style={{ color: 'var(--text-muted)' }}>نام</th>
                  {permKeys.map((k) => (
                    <th key={k} className={th} style={{ color: 'var(--text-muted)' }}>
                      {PERM_LABEL[k] || k}
                    </th>
                  ))}
                  <th className={th} style={{ color: 'var(--text-muted)' }}>سیستمی</th>
                  <th className={th} style={{ color: 'var(--text-muted)' }}>عملیات</th>
                </tr>
              </thead>
              <tbody>
                {roles.map((r) => (
                  <tr key={r.id} style={{ borderTop: '1px solid var(--border)' }}>
                    <td className={td} style={{ color: 'var(--text)' }}>{r.name}</td>
                    {permKeys.map((k) => (
                      <td key={k} className={td} style={{ color: 'var(--text-muted)' }}>
                        {r[k] ? '✓' : '—'}
                      </td>
                    ))}
                    <td className={td} style={{ color: 'var(--text-muted)' }}>
                      {r.is_system ? 'بله' : 'خیر'}
                    </td>
                    <td className={td}>
                      <button
                        onClick={() => setRoleForm({ ...r })}
                        className="text-xs underline ml-2"
                        style={{ color: 'var(--brand)' }}
                      >
                        ویرایش
                      </button>
                      {!r.is_system && (
                        <button onClick={() => delRole(r)} className="text-xs text-red-600">
                          حذف
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
                {roles.length === 0 && (
                  <tr><td className={td} colSpan={permKeys.length + 3}>نقشی نیست</td></tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === 'invitations' && (
        <div className="space-y-4">
          <form onSubmit={invite} className="flex gap-2">
            <input
              type="email"
              required
              placeholder="ایمیل برای دعوت..."
              value={newInvite}
              onChange={(e) => setNewInvite(e.target.value)}
              dir="ltr"
              className="border rounded-lg px-3 py-2 flex-1 max-w-md"
              style={{ background: 'var(--surface)', color: 'var(--text)', borderColor: 'var(--border)' }}
            />
            <button
              type="submit"
              className="px-5 py-2 rounded-lg text-white text-sm"
              style={{ background: 'var(--brand)' }}
            >
              ارسال دعوت
            </button>
          </form>
          <div className="overflow-x-auto shadow-sm" style={card}>
            <table className="w-full">
              <thead style={{ background: 'var(--surface-alt)' }}>
                <tr>
                  <th className={th} style={{ color: 'var(--text-muted)' }}>ایمیل</th>
                  <th className={th} style={{ color: 'var(--text-muted)' }}>کد</th>
                  <th className={th} style={{ color: 'var(--text-muted)' }}>وضعیت</th>
                </tr>
              </thead>
              <tbody>
                {invitations.map((i) => (
                  <tr key={i.id} style={{ borderTop: '1px solid var(--border)' }}>
                    <td className={td} dir="ltr" style={{ color: 'var(--text)' }}>{i.email}</td>
                    <td className={td} dir="ltr" style={{ color: 'var(--text-muted)', fontSize: 12 }}>
                      {i.code}
                    </td>
                    <td className={td} style={{ color: 'var(--text)' }}>
                      {i.is_accepted ? 'پذیرفته شده' : 'در انتظار'}
                    </td>
                  </tr>
                ))}
                {invitations.length === 0 && (
                  <tr><td className={td} colSpan={3}>دعوتی نیست</td></tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === 'tenants' && (
        <div className="overflow-x-auto shadow-sm" style={card}>
          <table className="w-full">
            <thead style={{ background: 'var(--surface-alt)' }}>
              <tr>
                <th className={th} style={{ color: 'var(--text-muted)' }}>نام</th>
                <th className={th} style={{ color: 'var(--text-muted)' }}>کاربران</th>
                <th className={th} style={{ color: 'var(--text-muted)' }}>سرنخ‌ها</th>
                <th className={th} style={{ color: 'var(--text-muted)' }}>کارفرماها</th>
              </tr>
            </thead>
            <tbody>
              {tenants.map((t) => (
                <tr key={t.id} style={{ borderTop: '1px solid var(--border)' }}>
                  <td className={td} style={{ color: 'var(--text)' }}>{t.name}</td>
                  <td className={td} dir="ltr" style={{ color: 'var(--text)' }}>{t.users_count}</td>
                  <td className={td} dir="ltr" style={{ color: 'var(--text)' }}>{t.leads_count}</td>
                  <td className={td} dir="ltr" style={{ color: 'var(--text)' }}>{t.clients_count}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === 'clients' && (
        <div className="overflow-x-auto shadow-sm" style={card}>
          <table className="w-full">
            <thead style={{ background: 'var(--surface-alt)' }}>
              <tr>
                <th className={th} style={{ color: 'var(--text-muted)' }}>نام</th>
                <th className={th} style={{ color: 'var(--text-muted)' }}>شرکت</th>
                <th className={th} style={{ color: 'var(--text-muted)' }}>ایمیل</th>
                <th className={th} style={{ color: 'var(--text-muted)' }}>فعال</th>
              </tr>
            </thead>
            <tbody>
              {clients.map((c) => (
                <tr key={c.id} style={{ borderTop: '1px solid var(--border)' }}>
                  <td className={td} style={{ color: 'var(--text)' }}>{c.full_name}</td>
                  <td className={td} style={{ color: 'var(--text)' }}>{c.company_name}</td>
                  <td className={td} dir="ltr" style={{ color: 'var(--text)' }}>{c.email}</td>
                  <td className={td} style={{ color: 'var(--text)' }}>{c.is_active ? 'بله' : 'خیر'}</td>
                </tr>
              ))}
              {clients.length === 0 && (
                <tr><td className={td} colSpan={4}>کارفرمایی نیست</td></tr>
              )}
            </tbody>
          </table>
        </div>
      )}

      {tab === 'audit' && (
        <div className="space-y-3">
          <div className="flex flex-wrap gap-2">
            {['all', 'internal', 'confidential', 'public'].map((c) => (
              <button
                key={c}
                onClick={() => setAuditClass(c)}
                className="px-3 py-1.5 rounded-lg text-xs border"
                style={
                  auditClass === c
                    ? { background: 'var(--brand)', color: '#fff', borderColor: 'var(--brand)' }
                    : { background: 'var(--surface)', color: 'var(--text)', borderColor: 'var(--border)' }
                }
              >
                {c === 'all' ? 'همه' : (CLASS_LABEL[c] || c)}
              </button>
            ))}
          </div>

          <div className="overflow-x-auto shadow-sm" style={card}>
            <table className="w-full">
              <thead style={{ background: 'var(--surface-alt)' }}>
                <tr>
                  <th className={th} style={{ color: 'var(--text-muted)' }}>زمان</th>
                  <th className={th} style={{ color: 'var(--text-muted)' }}>کاربر</th>
                  <th className={th} style={{ color: 'var(--text-muted)' }}>عملیات</th>
                  <th className={th} style={{ color: 'var(--text-muted)' }}>مدل</th>
                  <th className={th} style={{ color: 'var(--text-muted)' }}>شیء</th>
                  <th className={th} style={{ color: 'var(--text-muted)' }}>طبقه‌بندی</th>
                </tr>
              </thead>
              <tbody>
                {(auditClass === 'all'
                  ? logs
                  : logs.filter((l) => l.classification === auditClass)
                ).map((l) => (
                  <tr key={l.id} style={{ borderTop: '1px solid var(--border)' }}>
                    <td className={td} dir="ltr" style={{ color: 'var(--text-muted)', fontSize: 12 }}>
                      {new Date(l.created_at).toLocaleString('fa-IR')}
                    </td>
                    <td className={td} dir="ltr" style={{ color: 'var(--text)' }}>
                      {l.actor_email || 'سیستم'}
                    </td>
                    <td className={td} style={{ color: 'var(--text)' }}>
                      {ACTION_LABEL[l.action] || l.action}
                    </td>
                    <td className={td} dir="ltr" style={{ color: 'var(--text)' }}>
                      {l.model_name}
                    </td>
                    <td className={td} style={{ color: 'var(--text)' }}>
                      {l.object_code}
                    </td>
                    <td className={td}>
                      <span
                        className={`px-2 py-1 rounded text-xs ${CLASS_STYLE[l.classification] || 'bg-gray-100 text-gray-600'}`}
                      >
                        {l.classification_display || CLASS_LABEL[l.classification] || l.classification}
                      </span>
                    </td>
                  </tr>
                ))}
                {logs.length === 0 && (
                  <tr><td className={td} colSpan={6}>لاگی نیست</td></tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  )
}