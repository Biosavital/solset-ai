import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import api from '../api/client'

export const DEFAULT_BRANDING = {
  name: 'سولست',
  primary_color: '#7F1734',
  logo_url: '',
  tagline: '',
  code: '',
  city: '',
  latitude: null,
  longitude: null,
  timezone: 'Asia/Tehran',
}

export function normalizeBranding(raw) {
  return { ...DEFAULT_BRANDING, ...(raw || {}) }
}

function hexToRgb(hex) {
  const clean = (hex || '#7F1734').replace('#', '').trim()
  const full = clean.length === 3
    ? clean.split('').map((c) => c + c).join('')
    : clean.padEnd(6, '0').slice(0, 6)
  const n = parseInt(full, 16)
  if (Number.isNaN(n)) return { r: 127, g: 23, b: 52 }
  return { r: (n >> 16) & 255, g: (n >> 8) & 255, b: n & 255 }
}

function shade({ r, g, b }, factor) {
  const f = (v) => Math.max(0, Math.min(255, Math.round(v * factor)))
  return `#${[f(r), f(g), f(b)].map((v) => v.toString(16).padStart(2, '0')).join('')}`
}

/**
 * Apply tenant branding as CSS custom properties. We set `--tenant-*` (not
 * `--brand` directly) so the `.dark` theme can still compute its own tint.
 */
export function applyBranding(raw) {
  const b = normalizeBranding(raw)
  const rgb = hexToRgb(b.primary_color)
  const root = document.documentElement
  root.style.setProperty('--tenant-brand', b.primary_color || DEFAULT_BRANDING.primary_color)
  root.style.setProperty('--tenant-brand-dark', shade(rgb, 0.62))
  root.style.setProperty('--tenant-brand-soft', `rgba(${rgb.r}, ${rgb.g}, ${rgb.b}, 0.10)`)
}

const BrandingContext = createContext(null)

export function BrandingProvider({ children }) {
  const [branding, setBranding] = useState(DEFAULT_BRANDING)

  const refresh = useCallback(() => {
    if (!localStorage.getItem('access')) return Promise.resolve(null)
    return api.get('/tenant/branding/')
      .then((res) => {
        const next = normalizeBranding(res.data)
        setBranding(next)
        applyBranding(next)
        return next
      })
      .catch(() => null)
  }, [])

  useEffect(() => { refresh() }, [refresh])

  const value = useMemo(() => ({ branding, refresh }), [branding, refresh])
  return <BrandingContext.Provider value={value}>{children}</BrandingContext.Provider>
}

export function useBranding() {
  const ctx = useContext(BrandingContext)
  // Fallback keeps the hook usable outside the provider (e.g. tests).
  const [fallback, setFallback] = useState(DEFAULT_BRANDING)
  useEffect(() => {
    if (ctx) return undefined
    let active = true
    api.get('/tenant/branding/')
      .then((res) => {
        if (!active) return
        const next = normalizeBranding(res.data)
        setFallback(next)
        applyBranding(next)
      })
      .catch(() => {})
    return () => { active = false }
  }, [ctx])
  return ctx ? ctx.branding : fallback
}

export function useBrandingState() {
  return useContext(BrandingContext)
}
