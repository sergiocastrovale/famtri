import 'leaflet/dist/leaflet.css'
import * as L from 'leaflet'
import { onBeforeUnmount, onMounted, type Ref } from 'vue'

export interface MapPlace {
  key: string
  name: string
  at: [lat: number, lon: number]
  count: number
  /** colour of the circle: father's side, mother's side or both */
  side: 'a' | 'b' | 'm'
}

const TILES =
  'https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}'
const NORTH_PORTUGAL: [number, number] = [41.45, -8.2]

/** A street map with one circle per place; the circle grows with the number of people. */
export function usePlacesMap(
  element: Readonly<Ref<HTMLElement | null>>,
  on: { select: (key: string) => void; offline: () => void },
) {
  let map: L.Map | null = null
  const layer = L.layerGroup()
  let places: MapPlace[] = []
  let selected: string | null = null
  let home: string | undefined

  onMounted(() => {
    map = L.map(element.value!, { zoomControl: false }).setView(NORTH_PORTUGAL, 9)
    L.control.zoom({ position: 'bottomright' }).addTo(map)
    L.tileLayer(TILES, { maxZoom: 18, attribution: 'Tiles &copy; Esri' })
      .on('tileerror', () => navigator.onLine || on.offline())
      .addTo(map)
    layer.addTo(map)
    map.on('zoomend', draw)
  })
  onBeforeUnmount(() => map?.remove())

  const radius = (place: MapPlace) => Math.round(10 + Math.log2(place.count + 1) * 3.2)

  function draw() {
    if (!map) return
    layer.clearLayers()
    const sorted = [...places].sort((a, b) => b.count - a.count)
    const start = sorted.find((place) => place.key === home)
    if (start) {
      for (const place of sorted) {
        if (place === start) continue
        L.polyline([start.at, place.at], {
          color: '#a8874f',
          weight: 1,
          opacity: 0.7,
          interactive: false,
        }).addTo(layer)
      }
    }
    const circles = sorted.map((place) => ({
      place,
      r: radius(place),
      ...pick(map!.latLngToContainerPoint(place.at)),
    }))
    const labels: Box[] = []
    circles.forEach(({ place, r, x, y }, i) => {
      const icon = L.divIcon({
        className: `mk ${place.side}${place.key === selected ? ' on' : ''}`,
        html: `<i>${place.count}</i>`,
        iconSize: [2 * r, 2 * r],
      })
      const marker = L.marker(place.at, {
        icon,
        title: `${place.name} · ${place.count}`,
        zIndexOffset: i * 10,
      })
        .on('click', () => on.select(place.key))
        .addTo(layer)
      // the name goes under the circle only where it covers no other circle or name
      const width = place.name.length * 6.4 + 16
      const label: Box = { left: x - width / 2, right: x + width / 2, top: y + r + 2, bottom: y + r + 22 }
      const covers =
        labels.some((other) => overlap(label, other)) ||
        circles.some((other) => other.place !== place && distance(other, label) < other.r + 2)
      if (covers && place.key !== selected) return
      labels.push(label)
      const name = document.createElement('span')
      name.textContent = place.name
      marker.bindTooltip(name, { permanent: true, direction: 'bottom', offset: [0, r], className: 'mnm' })
    })
  }

  return {
    show(list: MapPlace[], current: string | null, homeKey?: string) {
      places = list
      selected = current
      home = homeKey
      draw()
    },
    fit(points: [number, number][]) {
      if (points.length) map?.fitBounds(points, { padding: [50, 50], maxZoom: 13, animate: false })
      else map?.setView(NORTH_PORTUGAL, 9)
    },
    /** after the page was hidden or changed size */
    refresh() {
      map?.invalidateSize()
      draw()
    },
  }
}

interface Box {
  left: number
  right: number
  top: number
  bottom: number
}
const pick = ({ x, y }: L.Point) => ({ x, y })
const overlap = (a: Box, b: Box) =>
  a.right >= b.left && a.left <= b.right && a.bottom >= b.top && a.top <= b.bottom
const distance = ({ x, y }: { x: number; y: number }, box: Box) =>
  Math.hypot(x - Math.max(box.left, Math.min(x, box.right)), y - Math.max(box.top, Math.min(y, box.bottom)))
