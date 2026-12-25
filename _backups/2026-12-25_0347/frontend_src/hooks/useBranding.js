import { useEffect, useState } from 'react'
import api from '../api/client'

const DEFAULT_BRANDING = {
  name: 'فن‌آوران بوردو',
  primary_color: '#7F1734',
  logo_url: '',
  tagline: '',
}

export function useBranding() {
  const [branding, setBranding] = useState(DEFAULT_BRANDING)

  useEffect(() => {
    let cancelled = false

    api.get('/tenant/branding/')
      .then((res) => {
        if (cancelled) return
        setBranding(res.data)
        document.documentElement.style.setProperty(
          '--brand',
          res.data.primary_color || DEFAULT_BRANDING.primary_color
        )
      })
      .catch(() => {
        // fallback: CSS var already set in index.css
      })

    return () => { cancelled = true }
  }, [])

  return branding
}