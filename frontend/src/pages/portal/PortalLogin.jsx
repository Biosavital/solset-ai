import { useEffect, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { ArrowLeft, Building2, Lock, Mail } from 'lucide-react'
import portalApi from '../../api/portalClient'
import api from '../../api/client'
import { DEFAULT_BRANDING, applyBranding, normalizeBranding } from '../../hooks/useBranding'
import { initials } from '../../lib/format'

function cachedBranding() {
  try {
    const raw = JSON.parse(localStorage.getItem('client_branding') || 'null')
    return raw ? normalizeBranding(raw) : DEFAULT_BRANDING
  } catch {
    return DEFAULT_BRANDING
  }
}

export default function PortalLogin() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [brand, setBrand] = useState(cachedBranding)
  const [params] = useSearchParams()
  const navigate = useNavigate()

  const tenantCode = params.get('tenant')

  useEffect(() => {
    applyBranding(brand)
    // Optional white-label: /portal/login?tenant=BRD
    if (!tenantCode) return undefined
    let active = true
    api.get('/tenant/branding/', { params: { tenant: tenantCode } })
      .then((res) => {
        if (!active) return
        const next = normalizeBranding(res.data)
        setBrand(next)
        applyBranding(next)
      })
      .catch(() => {})
    return () => { active = false }
  }, [tenantCode]) // eslint-disable-line react-hooks/exhaustive-deps

  async function handleSubmit(e) {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      const res = await portalApi.post('/client/token/', { email: email.trim(), password })
      localStorage.setItem('client_access', res.data.access)
      localStorage.setItem('client_refresh', res.data.refresh)
      // Fetch tenant branding for the portal in the background (cache for next visit).
      portalApi.get('/portal/branding/')
        .then(({ data }) => {
          const next = normalizeBranding(data)
          localStorage.setItem('client_branding', JSON.stringify(next))
          applyBranding(next)
        })
        .catch(() => {})
      navigate('/portal', { replace: true })
    } catch (err) {
      setError(
        err.response?.data?.non_field_errors?.[0] ||
          err.response?.data?.detail ||
          'ایمیل یا رمز عبور نادرست است.'
      )
    } finally {
      setLoading(false)
    }
  }

  return (
    <div dir="rtl" className="min-h-screen flex items-center justify-center p-4 sm:p-6" style={{ background: 'var(--surface-alt)' }}>
      <div
        className="w-full max-w-md rounded-3xl overflow-hidden"
        style={{ background: 'var(--surface)', border: '1px solid var(--border)', boxShadow: 'var(--shadow-md)' }}
      >
        <div
          className="p-7 text-center relative overflow-hidden"
          style={{ background: 'linear-gradient(150deg, var(--brand-solid) 0%, var(--brand-solid-hover) 100%)', color: '#fff' }}
        >
          <div className="absolute -top-16 -left-16 w-48 h-48 rounded-full" style={{ background: 'rgba(255,255,255,0.08)' }} aria-hidden="true" />
          <div className="relative inline-flex items-center justify-center mb-3">
            {brand.logo_url ? (
              <img src={brand.logo_url} alt={brand.name} className="w-14 h-14 rounded-2xl object-contain" style={{ background: '#fff', padding: 5 }} />
            ) : (
              <span
                className="w-14 h-14 rounded-2xl inline-flex items-center justify-center font-extrabold text-xl"
                style={{ background: 'rgba(255,255,255,0.16)', border: '1px solid rgba(255,255,255,0.28)' }}
                aria-hidden="true"
              >
                {initials(brand.name || 'سولست').slice(0, 1)}
              </span>
            )}
          </div>
          <h1 className="relative text-xl font-extrabold">پورتال کارفرما</h1>
          <p className="relative text-xs mt-1.5" style={{ color: 'rgba(255,255,255,0.85)' }}>
            {brand.name || 'سولست'} — مشاهده پیشرفت پروژه‌ها، مدارک و تیکت‌ها
          </p>
        </div>

        <form onSubmit={handleSubmit} className="p-7 space-y-4">
          <div>
            <label htmlFor="portal-email" className="block text-xs font-medium mb-1.5" style={{ color: 'var(--text)' }}>ایمیل</label>
            <div className="relative">
              <Mail size={16} className="absolute right-3 top-1/2 -translate-y-1/2 pointer-events-none" style={{ color: 'var(--text-muted)' }} aria-hidden="true" />
              <input
                id="portal-email"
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
            <label htmlFor="portal-password" className="block text-xs font-medium mb-1.5" style={{ color: 'var(--text)' }}>رمز عبور</label>
            <div className="relative">
              <Lock size={16} className="absolute right-3 top-1/2 -translate-y-1/2 pointer-events-none" style={{ color: 'var(--text-muted)' }} aria-hidden="true" />
              <input
                id="portal-password"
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
            <p role="alert" className="text-sm rounded-lg px-3 py-2" style={{ background: 'var(--danger-soft)', color: 'var(--danger)' }}>
              {error}
            </p>
          )}

          <button type="submit" disabled={loading} className="ui-btn ui-btn-primary w-full !min-h-12">
            {loading ? 'در حال ورود...' : 'ورود به پورتال'}
            {!loading && <ArrowLeft size={17} aria-hidden="true" />}
          </button>

          <div className="pt-4 text-xs flex items-center justify-between gap-2" style={{ borderTop: '1px solid var(--border)', color: 'var(--text-muted)' }}>
            <span className="inline-flex items-center gap-1"><Building2 size={13} aria-hidden="true" /> حساب کارفرما</span>
            <Link to="/login" className="ui-link font-semibold">ورود کارکنان سازمان</Link>
          </div>
        </form>
      </div>
    </div>
  )
}
