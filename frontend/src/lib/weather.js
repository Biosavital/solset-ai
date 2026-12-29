/** Keyless weather via Open-Meteo with 20-minute cache and silent failure. */

const CACHE_KEY = 'solset_weather_v1'
const CACHE_TTL = 20 * 60 * 1000
const REQUEST_TIMEOUT = 5000

// WMO weather interpretation codes → Persian label + bucket
export const WEATHER_CODES = {
  0: ['صاف', 'clear'],
  1: ['عمدتاً صاف', 'clear'],
  2: ['نیمه‌ابری', 'partly'],
  3: ['ابری', 'cloudy'],
  45: ['مه‌آلود', 'fog'],
  48: ['مه یخ‌زده', 'fog'],
  51: ['نم‌نم باران', 'rain'],
  53: ['نم‌نم باران', 'rain'],
  55: ['نم‌نم باران', 'rain'],
  56: ['باران یخ‌زده', 'rain'],
  57: ['باران یخ‌زده', 'rain'],
  61: ['باران سبک', 'rain'],
  63: ['باران', 'rain'],
  65: ['باران شدید', 'rain'],
  66: ['باران یخ‌زده', 'rain'],
  67: ['باران یخ‌زده شدید', 'rain'],
  71: ['برف سبک', 'snow'],
  73: ['برف', 'snow'],
  75: ['برف شدید', 'snow'],
  77: ['دانه‌های برف', 'snow'],
  80: ['رگبار باران', 'rain'],
  81: ['رگبار باران', 'rain'],
  82: ['رگبار شدید', 'rain'],
  85: ['رگبار برف', 'snow'],
  86: ['رگبار برف شدید', 'snow'],
  95: ['رعدوبرق', 'storm'],
  96: ['رعدوبرق با تگرگ', 'storm'],
  99: ['رعدوبرق شدید', 'storm'],
}

export function describeWeather(code) {
  const [label, bucket] = WEATHER_CODES[code] || ['—', 'cloudy']
  return { label, bucket }
}

export function readWeatherCache(key) {
  try {
    const raw = JSON.parse(sessionStorage.getItem(CACHE_KEY) || '{}')
    const hit = raw[key]
    if (hit && Date.now() - hit.at < CACHE_TTL) return hit.data
  } catch {
    // ignore storage errors
  }
  return null
}

export function writeWeatherCache(key, data) {
  try {
    const raw = JSON.parse(sessionStorage.getItem(CACHE_KEY) || '{}')
    raw[key] = { at: Date.now(), data }
    sessionStorage.setItem(CACHE_KEY, JSON.stringify(raw))
  } catch {
    // ignore storage errors
  }
}

export async function fetchWeather({ latitude, longitude, timezone = 'auto' }) {
  const lat = Number(latitude)
  const lon = Number(longitude)
  if (!Number.isFinite(lat) || !Number.isFinite(lon)) return null
  const key = `${lat.toFixed(3)},${lon.toFixed(3)}`
  const cached = readWeatherCache(key)
  if (cached) return cached

  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), REQUEST_TIMEOUT)
  try {
    const url = new URL('https://api.open-meteo.com/v1/forecast')
    url.searchParams.set('latitude', String(lat))
    url.searchParams.set('longitude', String(lon))
    url.searchParams.set('current', 'temperature_2m,weather_code,wind_speed_10m')
    url.searchParams.set('daily', 'temperature_2m_max,temperature_2m_min')
    url.searchParams.set('timezone', timezone || 'auto')
    url.searchParams.set('forecast_days', '1')
    const res = await fetch(url.toString(), { signal: controller.signal })
    if (!res.ok) return null
    const json = await res.json()
    const current = json.current || {}
    const daily = json.daily || {}
    const data = {
      temperature: current.temperature_2m,
      code: current.weather_code,
      wind: current.wind_speed_10m,
      max: daily.temperature_2m_max?.[0],
      min: daily.temperature_2m_min?.[0],
    }
    writeWeatherCache(key, data)
    return data
  } catch {
    return null
  } finally {
    clearTimeout(timer)
  }
}
