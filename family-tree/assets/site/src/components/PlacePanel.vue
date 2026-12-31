<script setup lang="ts">
import { computed } from 'vue'
import { t } from '../i18n'
import { docs } from '../lib/docs'
import { fullName, people } from '../lib/family'
import { firstYear, places } from '../lib/places'
import { relation } from '../lib/relations'
import { yearOf } from '../lib/text'
import { focus } from '../stores/focus'
import { openDoc, openPerson } from '../stores/overlays'

/** Who lived in a place, with their first records. */
const props = defineProps<{ placeKey: string; ids: string[] }>()
defineEmits<{ close: [] }>()

const MAX_EVENTS = 3
const residents = computed(() =>
  props.ids
    .map((id) => ({
      id,
      first: firstYear(id),
      events: (people[id].docs ?? [])
        .map(([date, title, , doc]) => ({ year: yearOf(date), title, doc }))
        .filter((event) => event.year)
        .sort((a, b) => a.year! - b.year!)
        .slice(0, MAX_EVENTS),
    }))
    .sort((a, b) => (a.first ?? 9999) - (b.first ?? 9999)),
)
const span = computed(() => {
  const years = residents.value.map((person) => person.first).filter((year) => year !== null)
  return years.length ? ` · ${years[0]}–${years.at(-1)}` : ''
})
const open = (id: string, doc?: string | null) => (doc && docs[doc] ? openDoc(doc) : openPerson(id))
</script>

<template>
  <div class="mp-side">
    <button class="mp-x" type="button" :aria-label="t.close" @click="$emit('close')">×</button>
    <div class="eyebrow">{{ t.mN(ids.length) }}{{ span }}</div>
    <h2>{{ places[placeKey].name }}</h2>
    <div v-for="person in residents" :key="person.id" class="mp-p">
      <button type="button" @click="openPerson(person.id)">
        <b>{{ fullName(person.id) }}</b><small>{{ relation(person.id, focus) }}</small>
      </button>
      <button
        v-for="(event, i) in person.events"
        :key="i"
        class="mp-e"
        type="button"
        @click="open(person.id, event.doc)"
      >
        <span>{{ event.year }}</span>{{ event.title }}
      </button>
    </div>
  </div>
</template>
