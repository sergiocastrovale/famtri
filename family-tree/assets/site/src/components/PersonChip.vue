<script setup lang="ts">
import { computed } from 'vue'
import { t } from '../i18n'
import { birthYear, isFemale, isHalfSibling, lastSurname, people, shortName } from '../lib/family'
import { openPerson } from '../stores/overlays'
import PersonFace from './PersonFace.vue'

/** siblingOf: show the whole given name, birth year and "half-brother" when it applies */
const props = defineProps<{ id: string; siblingOf?: string }>()

const label = computed(() => {
  const { id, siblingOf } = props
  if (!siblingOf) return shortName(id)
  return [
    `${people[id].name} ${lastSurname(id)}`.trim(),
    birthYear(id),
    isHalfSibling(id, siblingOf) && t.half(isFemale(id)),
  ]
    .filter(Boolean)
    .join(' · ')
})
</script>

<template>
  <button class="pchip" type="button" @click="openPerson(id)"><PersonFace :id="id" />{{ label }}</button>
</template>
