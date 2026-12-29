import { useEffect, useState } from 'react'
import portalApi from '../api/portalClient'
import { applyBranding, normalizeBranding, DEFAULT_BRANDING } from './useBranding'

const CACHE_KEY = 'client_branding'

function readCache() {
  try {
    const raw = JSON.parse(localStorage.getItem(CACHE_KEY) || 'null')
    return raw ? normalizeBranding(raw) : DEFAULT_BRANDING
  } catch {
    return DEFAULT_BRANDING
  }
}

/** Branding for the client portal; token comes from portalApi (client JWT). */
export function usePortalBranding() {
  const [branding, setBranding] = useState(() => {
    const cached = readCache()
    applyBranding(cached)
    return cached
  })

  useEffect(() => {
    let active = true
    portalApi.get('/portal/branding/')
      .then((res) => {
        if (!active) return
        const next = normalizeBranding(res.data)
        setBranding(next)
        applyBranding(next)
        try { localStorage.setItem(CACHE_KEY, JSON.stringify(next)) } catch { /* ignore */ }
      })
      .catch(() => {})
    return () => { active = false }
  }, [])

  return branding
}
