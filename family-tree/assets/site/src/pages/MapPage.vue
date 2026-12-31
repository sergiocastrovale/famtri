<script setup lang="ts">
import '../styles/map.css'
import { computed, onActivated, onMounted, ref, useTemplateRef, watch } from 'vue'
import PlacePanel from '../components/PlacePanel.vue'
import { useElementSize } from '../composables/useElementSize'
import { usePlacesMap, type MapPlace } from '../composables/usePlacesMap'
import { tree } from '../data/tree'
import { t } from '../i18n'
import { isKnown } from '../lib/family'
import { firstYear, isMapped, placeOf, places } from '../lib/places'
import { sideOf } from '../lib/relations'
import { focus, focusName, scope } from '../stores/focus'

const residents = computed(() =>
  [...scope.value]
    .filter(isKnown)
    .map((id) => ({ id, place: placeOf(id), year: firstYear(id) }))
    .filter((person): person is { id: string; place: string; year: number | null } => isMapped(person.place)),
)

/** the slider ends one step after the last year: "all years" */
const range = computed(() => {
  const years = [...scope.value]
    .filter(isKnown)
    .map(firstYear)
    .filter((year) => year !== null)
  return years.length
    ? { min: Math.floor(Math.min(...years) / 10) * 10, max: Math.max(...years) + 1 }
    : { min: 1900, max: 2001 }
})
const slider = ref(range.value.max)
const until = computed(() => (slider.value >= range.value.max ? null : slider.value))

const byPlace = computed(() => {
  const found = new Map<string, string[]>()
  for (const { id, place, year } of residents.value) {
    if (until.value && (year ?? 9999) > until.value) continue
    found.set(place, [...(found.get(place) ?? []), id])
  }
  return found
})
const marks = computed(() =>
  [...byPlace.value].map(([key, ids]): MapPlace => {
    const sides = ids.map((id) => sideOf(id, focus.value))
    const side = sides.every((s) => s === 'b') ? 'b' : sides.every((s) => s !== 'b') ? 'a' : 'm'
    return { key, name: places[key].name, at: point(key), count: ids.length, side }
  }),
)
const point = (key: string): [number, number] => [places[key].lat!, places[key].lon!]

const selected = ref<string | null>(null)
const offline = ref(false)
const canvas = useTemplateRef<HTMLElement>('canvas')
const size = useElementSize(canvas)
const map = usePlacesMap(canvas, {
  select: (key) => (selected.value = key),
  offline: () => (offline.value = true),
})

const show = () => map.show(marks.value, selected.value, tree.home)
let visible = false
let fitted: unknown = null
/** a new set of people: every year again, and the map around their places */
function fit() {
  if (!visible || fitted === residents.value) return
  fitted = residents.value
  selected.value = null
  slider.value = range.value.max
  map.refresh()
  map.fit([...new Set(residents.value.map((person) => person.place))].map(point))
  show()
}
onMounted(() => {
  visible = true
  fit()
})
onActivated(() => {
  visible = true
  map.refresh()
  fit()
})
watch(residents, fit, { flush: 'post' })
watch(size, () => map.refresh())
watch([marks, selected], () => {
  if (selected.value && !byPlace.value.has(selected.value)) selected.value = null
  show()
})
</script>

<template>
  <section class="view map-page" :aria-label="t.nav.map">
    <div class="mapstage">
      <div ref="canvas" class="mp" />
      <div class="mp-bar">
        <div class="fb">
          <input
            v-model.number="slider"
            type="range"
            :min="range.min"
            :max="range.max"
            :aria-label="t.year"
          />
          <span class="mp-year">{{ until ? t.until(until) : t.allYears }}</span>
        </div>
      </div>
      <PlacePanel
        v-if="selected && byPlace.has(selected)"
        :place-key="selected"
        :ids="byPlace.get(selected)!"
        @close="selected = null"
      />
      <div v-else-if="offline || !residents.length" class="mp-side">
        <div class="eyebrow">{{ t.places }}</div>
        <p class="empty">{{ offline ? t.mOff : t.mNone(focusName) }}</p>
      </div>
    </div>
  </section>
</template>
