import { useEffect } from 'react'
import L from 'leaflet'
import {
  MapContainer,
  Marker,
  TileLayer,
  useMap,
  useMapEvents,
} from 'react-leaflet'
import { Crosshair, MapPin } from 'lucide-react'
import 'leaflet/dist/leaflet.css'

const TILE_URL =
  import.meta.env.VITE_MAP_TILE_URL ||
  'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png'
const TILE_ATTRIBUTION =
  import.meta.env.VITE_MAP_TILE_ATTRIBUTION ||
  '&copy; OpenStreetMap contributors'

const DEFAULT_CENTER = [35.6892, 51.389]
const MAX_LAT = 90
const MAX_LNG = 180

const INPUT_STYLE = {
  background: 'var(--surface-alt)',
  color: 'var(--text)',
  border: '1px solid var(--border)',
}

function parseCoordinate(value, limit) {
  if (value === '' || value === null || value === undefined) return null
  const number = Number(value)
  if (!Number.isFinite(number)) return null
  if (number < -limit || number > limit) return null
  return number
}

function formatCoordinate(value) {
  return Number(value).toFixed(6)
}

function pickerIcon() {
  return L.divIcon({
    className: 'location-pin-wrapper',
    html: '<span class="location-pin-dot"></span>',
    iconSize: [30, 30],
    iconAnchor: [15, 15],
  })
}

function ClickHandler({ onPick }) {
  useMapEvents({
    click(event) {
      onPick(event.latlng.lat, event.latlng.lng)
    },
  })
  return null
}

function Recenter({ lat, lng }) {
  const map = useMap()
  useEffect(() => {
    if (lat === null || lng === null) return
    map.setView([lat, lng], Math.max(map.getZoom(), 7), { animate: true })
  }, [map, lat, lng])
  return null
}

export default function LocationPicker({
  latitude = '',
  longitude = '',
  onChange,
  height = 320,
}) {
  const lat = parseCoordinate(latitude, MAX_LAT)
  const lng = parseCoordinate(longitude, MAX_LNG)
  const hasPoint = lat !== null && lng !== null
  const partial =
    (String(latitude).trim() !== '' && lng === null) ||
    (String(longitude).trim() !== '' && lat === null)

  function pick(nextLat, nextLng) {
    onChange(formatCoordinate(nextLat), formatCoordinate(nextLng))
  }

  function clear() {
    onChange('', '')
  }

  return (
    <div className="space-y-2">
      <div
        dir="ltr"
        className="relative z-0 isolate overflow-hidden rounded-xl"
        style={{ height, border: '1px solid var(--border)' }}
      >
        <MapContainer
          center={hasPoint ? [lat, lng] : DEFAULT_CENTER}
          zoom={hasPoint ? 7 : 5}
          minZoom={3}
          maxZoom={18}
          scrollWheelZoom={false}
          style={{ height: '100%', width: '100%' }}
        >
          <TileLayer url={TILE_URL} attribution={TILE_ATTRIBUTION} />
          <ClickHandler onPick={pick} />
          <Recenter lat={lat} lng={lng} />
          {hasPoint && (
            <Marker
              position={[lat, lng]}
              icon={pickerIcon()}
              draggable
              eventHandlers={{
                dragend: (event) => {
                  const position = event.target.getLatLng()
                  pick(position.lat, position.lng)
                },
              }}
            />
          )}
        </MapContainer>
      </div>

      <div className="flex flex-wrap items-end gap-2" dir="rtl">
        <div className="min-w-[130px] flex-1">
          <label className="mb-1 block text-xs" style={{ color: 'var(--text-muted)' }}>
            عرض جغرافیایی (Latitude)
          </label>
          <input
            type="number"
            step="0.000001"
            min="-90"
            max="90"
            dir="ltr"
            className="ui-input"
            style={INPUT_STYLE}
            placeholder="35.689200"
            value={latitude}
            onChange={(event) => onChange(event.target.value, longitude)}
          />
        </div>
        <div className="min-w-[130px] flex-1">
          <label className="mb-1 block text-xs" style={{ color: 'var(--text-muted)' }}>
            طول جغرافیایی (Longitude)
          </label>
          <input
            type="number"
            step="0.000001"
            min="-180"
            max="180"
            dir="ltr"
            className="ui-input"
            style={INPUT_STYLE}
            placeholder="51.389000"
            value={longitude}
            onChange={(event) => onChange(latitude, event.target.value)}
          />
        </div>
        <button
          type="button"
          onClick={() => pick(DEFAULT_CENTER[0], DEFAULT_CENTER[1])}
          className="ui-btn ui-btn-ghost"
          title="انتخاب مرکز پیش‌فرض (تهران)"
        >
          <Crosshair size={15} aria-hidden="true" />
          تهران
        </button>
        <button
          type="button"
          onClick={clear}
          className="ui-btn ui-btn-ghost"
          disabled={!latitude && !longitude}
        >
          پاک‌کردن موقعیت
        </button>
      </div>

      <div
        className="flex items-start gap-1.5 text-xs"
        style={{ color: partial ? 'var(--danger)' : 'var(--text-muted)' }}
        dir="rtl"
      >
        <MapPin size={14} className="mt-0.5 shrink-0" aria-hidden="true" />
        <span>
          {partial
            ? 'عرض و طول جغرافیایی باید با هم و در محدوده معتبر ثبت شوند.'
            : 'روی نقشه کلیک کنید یا نشانگر را بکشید؛ می‌توانید مختصات را دستی هم وارد کنید.'}
          {hasPoint ? ` (${lat.toFixed(4)}, ${lng.toFixed(4)})` : ''}
        </span>
      </div>
    </div>
  )
}
