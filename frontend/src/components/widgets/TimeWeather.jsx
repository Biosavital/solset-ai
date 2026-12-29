import { useEffect, useMemo, useState } from 'react'
import {
  Cloud, CloudFog, CloudLightning, CloudRain, CloudSnow, CloudSun, Clock,
  MapPin, Moon, Sun, SunMedium, Wind,
} from 'lucide-react'
import { useBranding } from '../../hooks/useBranding'
import { describeWeather, fetchWeather } from '../../lib/weather'
import { faNum, formatJalali, formatTime } from '../../lib/format'

export const DEFAULT_LOCATION = {
  city: 'تهران',
  latitude: 35.6892,
  longitude: 51.389,
  timezone: 'Asia/Tehran',
}

export function resolveLocation(branding) {
  const lat = Number(branding?.latitude)
  const lon = Number(branding?.longitude)
  const hasCoords = Number.isFinite(lat) && Number.isFinite(lon)
  return {
    city: branding?.city || (hasCoords ? '' : DEFAULT_LOCATION.city),
    latitude: hasCoords ? lat : DEFAULT_LOCATION.latitude,
    longitude: hasCoords ? lon : DEFAULT_LOCATION.longitude,
    timezone: branding?.timezone || DEFAULT_LOCATION.timezone,
  }
}

export function WeatherIcon({ bucket, isNight, size = 18, className = '' }) {
  const props = { size, className, 'aria-hidden': true }
  if (isNight && (bucket === 'clear' || bucket === 'partly')) return <Moon {...props} />
  switch (bucket) {
    case 'clear': return <Sun {...props} />
    case 'partly': return <CloudSun {...props} />
    case 'rain': return <CloudRain {...props} />
    case 'snow': return <CloudSnow {...props} />
    case 'fog': return <CloudFog {...props} />
    case 'storm': return <CloudLightning {...props} />
    default: return <Cloud {...props} />
  }
}

export function useClock() {
  const [now, setNow] = useState(() => new Date())
  useEffect(() => {
    const id = setInterval(() => setNow(new Date()), 1000)
    return () => clearInterval(id)
  }, [])
  return now
}

export function useWeather({ latitude, longitude, timezone }) {
  const [weather, setWeather] = useState(null)
  useEffect(() => {
    let active = true
    fetchWeather({ latitude, longitude, timezone }).then((data) => {
      if (active && data) setWeather(data)
    })
    return () => { active = false }
  }, [latitude, longitude, timezone])
  return weather
}

function isNightIn(timezone, now) {
  try {
    const hour = Number(new Intl.DateTimeFormat('en-GB', {
      timeZone: timezone, hour: '2-digit', hour12: false,
    }).format(now))
    return hour < 6 || hour >= 19
  } catch {
    const h = now.getHours()
    return h < 6 || h >= 19
  }
}

/** Compact header chip: live clock + weather (weather silently hides on failure). */
export function TimeWeatherChip() {
  const branding = useBranding()
  const location = useMemo(() => resolveLocation(branding), [branding])
  const now = useClock()
  const weather = useWeather(location)
  const night = isNightIn(location.timezone, now)
  const desc = weather ? describeWeather(weather.code) : null

  return (
    <div
      className="flex items-center gap-3 rounded-full px-3 py-1.5 text-xs"
      style={{ background: 'var(--surface-2)', border: '1px solid var(--border)', color: 'var(--text)' }}
      aria-label="ساعت و آب‌وهوا"
    >
      <span className="flex items-center gap-1.5 font-semibold" style={{ fontVariantNumeric: 'tabular-nums' }}>
        <Clock size={14} aria-hidden="true" style={{ color: 'var(--brand)' }} />
        {formatTime(now, location.timezone, true)}
      </span>
      <span className="hidden sm:inline" style={{ color: 'var(--text-muted)' }}>
        {formatJalali(now, location.timezone, { weekday: 'short' })}
      </span>
      {weather && desc && (
        <>
          <span className="w-px h-4" style={{ background: 'var(--border)' }} aria-hidden="true" />
          <span className="flex items-center gap-1.5" title={location.city || undefined}>
            <WeatherIcon bucket={desc.bucket} isNight={night} size={16} />
            <span className="font-semibold" style={{ fontVariantNumeric: 'tabular-nums' }}>
              {faNum(Math.round(weather.temperature))}°
            </span>
            <span className="hidden md:inline" style={{ color: 'var(--text-muted)' }}>
              {desc.label}
            </span>
          </span>
        </>
      )}
    </div>
  )
}

/** Larger hero card for the role home. */
export function TimeWeatherCard() {
  const branding = useBranding()
  const location = useMemo(() => resolveLocation(branding), [branding])
  const now = useClock()
  const weather = useWeather(location)
  const night = isNightIn(location.timezone, now)
  const desc = weather ? describeWeather(weather.code) : null

  return (
    <div
      className="ui-card ui-card-pad flex flex-wrap items-center justify-between gap-5"
      aria-label="ساعت و آب‌وهوا"
    >
      <div className="flex items-center gap-4">
        <div
          className="w-14 h-14 rounded-2xl flex items-center justify-center shrink-0"
          style={{ background: 'var(--brand-soft)', color: 'var(--brand)' }}
        >
          {night
            ? <Moon size={26} aria-hidden="true" />
            : <SunMedium size={26} aria-hidden="true" />}
        </div>
        <div>
          <div
            className="text-3xl font-extrabold leading-none tracking-tight"
            style={{ fontVariantNumeric: 'tabular-nums', color: 'var(--text)' }}
            dir="ltr"
          >
            {formatTime(now, location.timezone, true)}
          </div>
          <div className="text-sm mt-1.5" style={{ color: 'var(--text-muted)' }}>
            {formatJalali(now, location.timezone, { weekday: 'long', month: 'long', year: 'numeric' })}
          </div>
        </div>
      </div>

      {weather && desc ? (
        <div className="flex items-center gap-4">
          <WeatherIcon bucket={desc.bucket} isNight={night} size={34} className="shrink-0" />
          <div>
            <div className="flex items-baseline gap-2">
              <span className="text-2xl font-extrabold" style={{ fontVariantNumeric: 'tabular-nums' }}>
                {faNum(Math.round(weather.temperature))}°
              </span>
              <span className="text-sm font-medium">{desc.label}</span>
            </div>
            <div
              className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs mt-1"
              style={{ color: 'var(--text-muted)' }}
            >
              <span className="inline-flex items-center gap-1">
                <MapPin size={12} aria-hidden="true" />
                {location.city || 'موقعیت سازمان'}
              </span>
              <span>
                کمینه {faNum(Math.round(weather.min))}° / بیشینه {faNum(Math.round(weather.max))}°
              </span>
              {weather.wind !== undefined && weather.wind !== null && (
                <span className="inline-flex items-center gap-1">
                  <Wind size={12} aria-hidden="true" />
                  {faNum(Math.round(weather.wind))} km/h
                </span>
              )}
            </div>
          </div>
        </div>
      ) : (
        <div className="text-xs max-w-[220px]" style={{ color: 'var(--text-muted)' }}>
          <div className="inline-flex items-center gap-1.5 font-medium" style={{ color: 'var(--text)' }}>
            <MapPin size={13} aria-hidden="true" />
            {location.city || 'موقعیت سازمان'}
          </div>
          <p className="mt-1 leading-5">
            برای نمایش آب‌وهوا، شهر سازمان را از «تنظیمات ← برندینگ و موقعیت» تنظیم کنید.
          </p>
        </div>
      )}
    </div>
  )
}
