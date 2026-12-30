import { useEffect, useMemo, useRef } from 'react'
import L from 'leaflet'
import { MapContainer, TileLayer, useMap } from 'react-leaflet'
import { MarkerClusterGroup } from 'leaflet.markercluster'
import 'leaflet/dist/leaflet.css'
import 'leaflet.markercluster/dist/MarkerCluster.Default.css'

const TILE_URL =
  import.meta.env.VITE_MAP_TILE_URL ||
  'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png'
const TILE_ATTRIBUTION =
  import.meta.env.VITE_MAP_TILE_ATTRIBUTION ||
  '&copy; OpenStreetMap contributors'

const STATUS_COLORS = {
  planned: '#2563eb',
  active: '#059669',
  completed: '#7c3aed',
  on_hold: '#d97706',
  cancelled: '#dc2626',
}

const STATUS_LABELS = {
  planned: 'برنامه‌ریزی‌شده',
  active: 'فعال',
  completed: 'تکمیل‌شده',
  on_hold: 'متوقف',
  cancelled: 'لغوشده',
}

const SCALE_LABELS = {
  micro: 'خرد (≤1 MW)',
  small: 'کوچک (1–5 MW)',
  medium: 'متوسط (5–30 MW)',
  large: 'بزرگ (>30 MW)',
}

function escapeHtml(value) {
  return String(value ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#39;')
}

function markerIcon(site) {
  const color = STATUS_COLORS[site.status] || '#64748b'
  return L.divIcon({
    className: 'site-marker-wrapper',
    html: `<span class="site-marker-dot" style="background:${color}"></span>`,
    iconSize: [24, 24],
    iconAnchor: [12, 12],
    popupAnchor: [0, -13],
  })
}

function popupHtml(site) {
  const capacity = Number(site.total_capacity_kw || 0)
  const capacityText = Number.isFinite(capacity)
    ? capacity.toLocaleString('fa-IR', { maximumFractionDigits: 2 })
    : '—'
  const status = STATUS_LABELS[site.status] || site.status
  const scale = SCALE_LABELS[site.scale_band] || site.scale_band
  return `
    <div dir="rtl" class="site-popup">
      <div class="site-popup-title">${escapeHtml(site.name || site.code)}</div>
      <div class="site-popup-row"><span>کد:</span><b dir="ltr">${escapeHtml(site.code)}</b></div>
      <div class="site-popup-row"><span>موقعیت:</span><b>${escapeHtml(site.province)} / ${escapeHtml(site.city)}</b></div>
      <div class="site-popup-row"><span>ظرفیت:</span><b>${capacityText} kW</b></div>
      <div class="site-popup-row"><span>مقیاس:</span><b>${escapeHtml(scale)}</b></div>
      <div class="site-popup-row"><span>وضعیت:</span><b>${escapeHtml(status)}</b></div>
      <div class="site-popup-row"><span>برنامه:</span><b>${escapeHtml(site.program_name || '—')}</b></div>
    </div>
  `
}

function MapBounds({ sites }) {
  const map = useMap()

  useEffect(() => {
    const points = sites
      .map((site) => [Number(site.latitude), Number(site.longitude)])
      .filter(([lat, lng]) => Number.isFinite(lat) && Number.isFinite(lng))
    if (points.length === 0) {
      map.setView([35.6892, 51.389], 5)
      return
    }
    if (points.length === 1) {
      map.setView(points[0], Math.max(map.getZoom(), 8))
      return
    }
    map.fitBounds(L.latLngBounds(points), { padding: [36, 36], maxZoom: 10 })
  }, [map, sites])

  return null
}

function ClusteredMarkers({ sites, onSelect }) {
  const map = useMap()
  const onSelectRef = useRef(onSelect)

  useEffect(() => {
    onSelectRef.current = onSelect
  }, [onSelect])

  useEffect(() => {
    const clusterGroup = new MarkerClusterGroup({
      showCoverageOnHover: false,
      maxClusterRadius: 55,
      spiderfyOnMaxZoom: true,
      removeOutsideVisibleBounds: true,
      iconCreateFunction: (cluster) =>
        L.divIcon({
          html: `<div class="sites-cluster">${cluster.getChildCount()}</div>`,
          className: 'sites-cluster-wrapper',
          iconSize: L.point(42, 42),
          iconAnchor: [21, 21],
        }),
    })

    sites.forEach((site) => {
      const lat = Number(site.latitude)
      const lng = Number(site.longitude)
      if (!Number.isFinite(lat) || !Number.isFinite(lng)) return
      const marker = L.marker([lat, lng], {
        icon: markerIcon(site),
        title: site.name || site.code,
      })
      marker.bindPopup(popupHtml(site), { maxWidth: 280 })
      marker.on('click', () => onSelectRef.current?.(site.id))
      clusterGroup.addLayer(marker)
    })

    clusterGroup.addTo(map)
    return () => {
      map.removeLayer(clusterGroup)
      clusterGroup.clearLayers()
    }
  }, [map, sites])

  return null
}

export default function SitesMap({ sites = [], onSelect, height = '62vh', minHeight = 360 }) {
  const mappedSites = useMemo(
    () =>
      sites.filter(
        (site) =>
          Number.isFinite(Number(site.latitude)) &&
          Number.isFinite(Number(site.longitude)),
      ),
    [sites],
  )

  return (
    <div
      dir="ltr"
      className="relative z-0 isolate overflow-hidden rounded-2xl"
      style={{
        height,
        minHeight,
        border: '1px solid var(--border)',
        background: 'var(--surface-alt)',
      }}
    >
      <MapContainer
        center={[35.6892, 51.389]}
        zoom={5}
        minZoom={3}
        maxZoom={18}
        scrollWheelZoom={false}
        style={{ height: '100%', width: '100%' }}
      >
        <TileLayer url={TILE_URL} attribution={TILE_ATTRIBUTION} />
        <MapBounds sites={mappedSites} />
        <ClusteredMarkers sites={mappedSites} onSelect={onSelect} />
      </MapContainer>

      {mappedSites.length === 0 && (
        <div
          dir="rtl"
          className="pointer-events-none absolute inset-0 z-[500] flex items-center justify-center p-4"
        >
          <div
            className="rounded-2xl px-5 py-4 text-center text-sm shadow-sm"
            style={{
              background: 'var(--surface)',
              color: 'var(--text-muted)',
              border: '1px solid var(--border)',
            }}
          >
            هیچ سایتی با مختصات ثبت‌شده برای نمایش در نقشه وجود ندارد.
            <span className="mt-1 block text-xs">
              سایت‌های بدون مختصات در فهرست و شمارنده «بدون موقعیت» آمده‌اند.
            </span>
          </div>
        </div>
      )}
    </div>
  )
}
