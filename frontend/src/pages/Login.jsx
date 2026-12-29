import { useEffect, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { ArrowLeft, BarChart3, Lock, Mail, ShieldCheck, Sparkles } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { useBranding, applyBranding, normalizeBranding, DEFAULT_BRANDING } from '../hooks/useBranding'
import api from '../api/client'
import { initials } from '../lib/format'

export default function Login() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const { login } = useAuth()
  const branding = useBranding()
  const [publicBranding, setPublicBranding] = useState(null)
  const [params] = useSearchParams()
  const navigate = useNavigate()

  // Login pages can be white-labelled with ?tenant=BRD before authentication.
  const tenantCode = params.get('tenant')
  useEffect(() => {
    if (!tenantCode) return undefined
    let active = true
    api.get('/tenant/branding/', { params: { tenant: tenantCode } })
      .then((res) => {
        if (!active) return
        const next = normalizeBranding(res.data)
        setPublicBranding(next)
        applyBranding(next)
      })
      .catch(() => {})
    return () => { active = false }
  }, [tenantCode])

  const brand = publicBranding || branding || DEFAULT_BRANDING

  async function handleSubmit(e) {
    e.preventDefault()
    setError('')
    setBusy(true)
    try {
      await login(email.trim(), password)
      navigate('/', { replace: true })
    } catch (err) {
      const data = err.response?.data
      setError(data?.detail || data?.non_field_errors?.[0] || 'ایمیل یا رمز عبور نادرست است.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div
      dir="rtl"
      className="min-h-screen flex items-center justify-center p-4 sm:p-6"
      style={{ background: 'var(--surface-alt)' }}
    >
      <div
        className="w-full max-w-4xl grid grid-cols-1 md:grid-cols-2 rounded-3xl overflow-hidden"
        style={{ background: 'var(--surface)', border: '1px solid var(--border)', boxShadow: 'var(--shadow-md)' }}
      >
        {/* Brand panel */}
        <aside
          className="relative hidden md:flex flex-col justify-between p-8 overflow-hidden"
          style={{ background: 'linear-gradient(150deg, var(--brand-solid) 0%, var(--brand-solid-hover) 100%)', color: '#fff' }}
        >
          <div
            className="absolute -top-20 -left-20 w-64 h-64 rounded-full"
            style={{ background: 'rgba(255,255,255,0.08)' }}
            aria-hidden="true"
          />
          <div
            className="absolute -bottom-24 -right-16 w-72 h-72 rounded-full"
            style={{ background: 'rgba(255,255,255,0.06)' }}
            aria-hidden="true"
          />
          <div className="relative">
            <div className="flex items-center gap-3">
              {brand.logo_url ? (
                <img
                  src={brand.logo_url}
                  alt={brand.name}
                  className="w-12 h-12 rounded-xl object-contain"
                  style={{ background: '#fff', padding: 4 }}
                />
              ) : (
                <span
                  className="w-12 h-12 rounded-xl inline-flex items-center justify-center font-extrabold text-lg"
                  style={{ background: 'rgba(255,255,255,0.16)', border: '1px solid rgba(255,255,255,0.28)' }}
                  aria-hidden="true"
                >
                  {initials(brand.name || 'سولست').slice(0, 1)}
                </span>
              )}
              <div>
                <div className="font-extrabold text-lg leading-tight">{brand.name || 'سولست'}</div>
                {brand.tagline && (
                  <div className="text-xs mt-0.5" style={{ color: 'rgba(255,255,255,0.82)' }}>
                    {brand.tagline}
                  </div>
                )}
              </div>
            </div>

            <h1 className="text-2xl font-extrabold mt-10 leading-relaxed">
              مدیریت هوشمند پروژه‌های انرژی
            </h1>
            <p className="text-sm mt-3 leading-7" style={{ color: 'rgba(255,255,255,0.85)' }}>
              از توسعه و مجوزها تا تأمین تجهیزات، اجرا و گزارش‌های ماهانه — همه در یک فضای کاری یکپارچه.
            </p>
          </div>

          <ul className="relative space-y-3 mt-10 text-sm">
            {[
              { icon: BarChart3, text: 'پیشرفت وزنی WBS و گزارش‌های ماهانه' },
              { icon: ShieldCheck, text: 'دسترسی نقش‌محور و گردش‌کار تأیید' },
              { icon: Sparkles, text: 'نمای اختصاصی برای هر نقش سازمانی' },
            ].map(({ icon: Icon, text }) => (
              <li key={text} className="flex items-center gap-2.5" style={{ color: 'rgba(255,255,255,0.92)' }}>
                <span
                  className="w-8 h-8 rounded-lg inline-flex items-center justify-center shrink-0"
                  style={{ background: 'rgba(255,255,255,0.14)' }}
                >
                  <Icon size={16} aria-hidden="true" />
                </span>
                {text}
              </li>
            ))}
          </ul>
        </aside>

        {/* Form panel */}
        <div className="p-7 sm:p-9 flex flex-col justify-center">
          <div className="md:hidden flex items-center gap-3 mb-6">
            <span
              className="w-10 h-10 rounded-xl inline-flex items-center justify-center font-extrabold"
              style={{ background: 'var(--brand-solid)', color: '#fff' }}
              aria-hidden="true"
            >
              {initials(brand.name || 'سولست').slice(0, 1)}
            </span>
            <div>
              <div className="font-extrabold text-sm">{brand.name || 'سولست'}</div>
              {brand.tagline && (
                <div className="text-xs" style={{ color: 'var(--text-muted)' }}>{brand.tagline}</div>
              )}
            </div>
          </div>

          <h2 className="text-xl font-extrabold" style={{ color: 'var(--text)' }}>ورود به حساب کاربری</h2>
          <p className="text-xs mt-1.5" style={{ color: 'var(--text-muted)' }}>
            با ایمیل سازمانی و رمز عبور خود وارد شوید.
          </p>

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            <div>
              <label htmlFor="login-email" className="block text-xs font-medium mb-1.5" style={{ color: 'var(--text)' }}>
                ایمیل
              </label>
              <div className="relative">
                <Mail
                  size={16}
                  className="absolute right-3 top-1/2 -translate-y-1/2 pointer-events-none"
                  style={{ color: 'var(--text-muted)' }}
                  aria-hidden="true"
                />
                <input
                  id="login-email"
                  type="email"
                  dir="ltr"
                  autoComplete="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="ui-input !pr-10 !pl-3 text-left"
                  placeholder="name@company.com"
                  required
                />
              </div>
            </div>

            <div>
              <label htmlFor="login-password" className="block text-xs font-medium mb-1.5" style={{ color: 'var(--text)' }}>
                رمز عبور
              </label>
              <div className="relative">
                <Lock
                  size={16}
                  className="absolute right-3 top-1/2 -translate-y-1/2 pointer-events-none"
                  style={{ color: 'var(--text-muted)' }}
                  aria-hidden="true"
                />
                <input
                  id="login-password"
                  type="password"
                  dir="ltr"
                  autoComplete="current-password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="ui-input !pr-10 !pl-3 text-left"
                  placeholder="••••••••"
                  required
                />
              </div>
            </div>

            {error && (
              <p
                role="alert"
                className="text-sm rounded-lg px-3 py-2"
                style={{ background: 'var(--danger-soft)', color: 'var(--danger)' }}
              >
                {error}
              </p>
            )}

            <button type="submit" disabled={busy} className="ui-btn ui-btn-primary w-full !min-h-12">
              {busy ? 'در حال ورود...' : 'ورود'}
              {!busy && <ArrowLeft size={17} aria-hidden="true" />}
            </button>
          </form>

          <div className="mt-6 pt-4 text-xs flex items-center justify-between gap-2"
            style={{ borderTop: '1px solid var(--border)', color: 'var(--text-muted)' }}>
            <span>ورود کارفرما از طریق پورتال اختصاصی انجام می‌شود.</span>
            <Link to="/portal/login" className="ui-link shrink-0 font-semibold">پورتال کارفرما</Link>
          </div>
        </div>
      </div>
    </div>
  )
}
