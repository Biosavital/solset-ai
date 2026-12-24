import { useEffect, useMemo, useState } from 'react'
import api from '../api/client'
import { useAuth } from '../context/AuthContext'
import { Link, useSearchParams } from 'react-router-dom'

const TABS = [
  ['users', 'کاربران و دسترسی'],
  ['roles', 'نقش‌ها و مجوزها'],
  ['invitations', 'دعوت‌ها'],
  ['tenants', 'فضاهای کاری'],
  ['clients', 'کارفرماها'],
  ['audit', 'لاگ‌های ممیزی'],
]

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
  const tab = params.get('tab') || 'users'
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
  const isSuper = !!user?.is_superuser

  const load = () => {
    Promise.allSettled([
      api.get('/roles/'),
      api.get('/team/members/'),
      api.get('/invitations/'),
      api.get('/tenants/'),
      api.get('/clients/'),
      api.get('/audit-logs/'),
    ]).then((res) => {
      const [r, u, i, t, c, l] = res.map((x) =>
        x.status === 'fulfilled' ? (x.value.data.results ?? x.value.data) : []
      )
      setRoles(r)
      setUsers(u)
      setInvitations(i)
      setTenants(t)
      setClients(c)
      setLogs(l)
    })
  }
  useEffect(load, [])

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

  if (!isSuper) {
    return (
      <div dir="rtl" className="min-h-screen p-8">
        این بخش فقط برای مدیر سیستم (Superadmin) قابل دسترسی است.
      </div>
    )
  }

  const card = { background: 'var(--surface)', borderRadius: '1rem' }
  const th = 'px-3 py-2 text-right text-xs font-medium'
  const td = 'px-3 py-2 text-sm'

  return (
    <div dir="rtl" className="min-h-screen p-6 space-y-4" style={{ background: 'var(--surface-alt)' }}>
      <header className="flex items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <h1 className="text-xl font-bold" style={{ color: 'var(--text)' }}>
            تنظیمات و سطوح دسترسی
          </h1>
          <span
            className="px-2 py-0.5 rounded-full text-xs font-bold"
            style={{ background: 'var(--brand-soft)', color: 'var(--brand)' }}
          >
            Core / Superadmin
          </span>
        </div>
        <Link
          to="/"
          className="px-4 py-2 rounded-lg border text-sm"
          style={{ borderColor: 'var(--border)', color: 'var(--text)' }}
        >
          ← بازگشت به داشبورد
        </Link>
      </header>

      <div className="flex flex-wrap gap-2">
        {TABS.map(([k, label]) => (
          <button
            key={k}
            onClick={() => setParams({ tab: k })}
            className="px-4 py-2 rounded-lg text-sm"
            style={
              tab === k
                ? { background: 'var(--brand)', color: '#fff' }
                : { background: 'var(--surface)', color: 'var(--text)' }
            }
          >
            {label}
          </button>
        ))}
      </div>

      {msg && <p className="text-sm text-green-600">{msg}</p>}
      {err && <p className="text-sm text-red-600 break-all">{err}</p>}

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
            onClick={() => setRoleForm({ name: '', order: 0 })}
            className="px-4 py-2 rounded-lg text-sm text-white"
            style={{ background: 'var(--brand)' }}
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