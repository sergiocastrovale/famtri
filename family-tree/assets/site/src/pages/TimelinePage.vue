<script setup lang="ts">
import '../styles/timeline.css'
import { computed, useTemplateRef } from 'vue'
import DocThumb from '../components/DocThumb.vue'
import PageSection from '../components/PageSection.vue'
import PersonChip from '../components/PersonChip.vue'
import { tree } from '../data/tree'
import { t } from '../i18n'
import { docs } from '../lib/docs'
import { people } from '../lib/family'
import { formatDate, yearOf } from '../lib/text'
import { isDocHidden, scope } from '../stores/focus'

interface FamilyEvent {
  kind: 'event'
  key: string
  year: number
  date: string
  title: string
  text: string
  doc: string | null
  who: string[]
}
interface Era {
  kind: 'era'
  key: string
  year: number
  title: string
}
const MAX_PEOPLE = 6
const history = [...(tree.history ?? [])].sort((a, b) => a[0] - b[0])

/** one entry per document (or per undocumented fact), with everyone it names */
const events = computed(() => {
  const found = new Map<string, FamilyEvent>()
  for (const id of scope.value) {
    for (const [date, title, text = '', doc] of people[id].docs ?? []) {
      const year = yearOf(date)
      if (!year || (doc && isDocHidden(doc))) continue
      const key = doc || `${year}|${title}|${id}`
      let event = found.get(key)
      if (!event) {
        event = { kind: 'event', key, year, date, title, text, doc: doc && docs[doc] ? doc : null, who: [] }
        found.set(key, event)
      }
      if (!event.who.includes(id)) event.who.push(id)
      event.text ||= text
    }
  }
  return [...found.values()].sort((a, b) => a.year - b.year || (a.date > b.date ? 1 : -1))
})

/** the events with the times around them */
const entries = computed(() => {
  const list: ((FamilyEvent & { showYear: boolean }) | Era)[] = []
  if (!events.value.length) return list
  const eras = history.filter((era) => era[0] >= events.value[0].year)
  let next = 0
  const addEras = (until: number) => {
    for (; next < eras.length && eras[next][0] <= until; next++) {
      const [year, , title] = eras[next]
      list.push({ kind: 'era', key: `era ${year} ${title}`, year, title: String(title ?? eras[next][1]) })
    }
  }
  let last = 0
  for (const event of events.value) {
    addEras(event.year)
    list.push({ ...event, showYear: event.year !== last })
    last = event.year
  }
  addEras(Math.max(last, new Date().getFullYear()))
  return list
})

const years = computed(() => [...new Set(events.value.map((event) => event.year))])
const chron = useTemplateRef<HTMLElement>('chron')
function goTo(year: number) {
  const smooth = !matchMedia('(prefers-reduced-motion: reduce)').matches
  chron.value
    ?.querySelector(`[data-year="${year}"]`)
    ?.scrollIntoView({ behavior: smooth ? 'smooth' : 'auto', block: 'start' })
}
</script>

<template>
  <PageSection :title="t.nav.time">
    <div v-if="entries.length" class="chron-page">
      <nav class="years" :aria-label="t.year">
        <button v-for="year in years" :key="year" type="button" @click="goTo(year)">{{ year }}</button>
      </nav>
      <ol ref="chron" class="chron">
        <template v-for="entry in entries" :key="entry.key">
          <li v-if="entry.kind === 'era'" class="ch-h">
            <span>{{ entry.year }}</span><b>{{ entry.title }}</b>
          </li>
          <li v-else class="ch-e" :data-year="entry.showYear ? entry.year : undefined">
            <div class="ch-y">{{ entry.showYear ? entry.year : '' }}</div>
            <div class="ch-img"><DocThumb v-if="entry.doc" :doc-key="entry.doc" /></div>
            <div class="ch-tx">
              <small>{{ formatDate(entry.date) }}</small>
              <h2>{{ entry.title }}</h2>
              <p v-if="entry.text" v-html="entry.text" />
              <div class="ch-who">
                <PersonChip v-for="id in entry.who.slice(0, MAX_PEOPLE)" :key="id" :id="id" />
              </div>
            </div>
          </li>
        </template>
      </ol>
    </div>
    <p v-else class="empty">—</p>
  </PageSection>
</template>
