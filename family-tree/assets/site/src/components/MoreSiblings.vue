<script setup lang="ts">
import { computed } from 'vue'
import { useCardDetails } from '../data/tree'
import { t } from '../i18n'
import { docs } from '../lib/docs'
import { byBirth, fullName, people } from '../lib/family'
import { relation } from '../lib/relations'
import { focus } from '../stores/focus'
import { openDoc } from '../stores/overlays'
import GradeChip from './GradeChip.vue'
import PersonChip from './PersonChip.vue'
import SiblingSearch from './SiblingSearch.vue'

/** The people behind a badge of the tree (siblings, or a sibling's descendants), each with where it comes from. */
const props = defineProps<{ id: string; ids: string[]; family?: boolean }>()

const details = useCardDetails()
const rows = computed(() =>
  (props.family ? props.ids : [...props.ids].sort(byBirth)).map((id) => {
    const { born, died, place, docs: records = [] } = people[id]
    return {
      id,
      facts: [born && `${t.born}: ${born}`, died && `${t.died}: ${died}`, place].filter(Boolean).join(' · '),
      records: [...new Set(records.map((entry) => entry[3]))].filter(
        (key) => !!key && !!docs[key],
      ) as string[],
      detail: details.value?.[id],
    }
  }),
)
</script>

<template>
  <div class="d-body more">
    <h2>{{ (family ? t.descH : t.moreH)(ids.length, fullName(id)) }}</h2>
    <SiblingSearch v-if="!family" :id="id" />
    <div v-for="row in rows" :key="row.id" class="ms-i">
      <div><PersonChip :id="row.id" :sibling-of="family ? undefined : id" /> <GradeChip :id="row.id" /></div>
      <p v-if="family">{{ relation(row.id, focus) }}</p>
      <p v-if="row.facts">{{ row.facts }}</p>
      <p v-if="details">
        <b>{{ t.src }}:</b> {{ row.detail?.src || t.noSrc }}
        <template v-if="row.detail?.link">
          · <a :href="row.detail.link" target="_blank" rel="noopener">{{ t.openDb }}</a>
        </template>
      </p>
      <p v-for="key in row.records" :key="key">
        <button class="textlink" type="button" @click="openDoc(key)">
          {{ t.seeDoc }}: {{ docs[key].title }}
        </button>
      </p>
    </div>
  </div>
</template>
