<script setup lang="ts">
import { computed } from 'vue'
import { fullImage, hasImage, tree, useCardDetails, useDocDetails } from '../data/tree'
import { t } from '../i18n'
import { docs } from '../lib/docs'
import {
  firstName,
  isKnown,
  knownChildren,
  knownParents,
  partnersOf,
  people,
  siblingSearch,
  siblingsOf,
} from '../lib/family'
import { gradeReason } from '../lib/grade'
import { relation, sideName, sideOf } from '../lib/relations'
import { focus, setFocus } from '../stores/focus'
import { closeAll } from '../stores/overlays'
import ChipList from './ChipList.vue'
import DocThumb from './DocThumb.vue'
import GradeChip from './GradeChip.vue'
import SiblingSearch from './SiblingSearch.vue'

const props = defineProps<{ id: string }>()

const details = useCardDetails()
const docDetails = useDocDetails()
const person = computed(() => people[props.id])
const detail = computed(() => details.value?.[props.id])
const facts = computed(() => {
  const { born, died, place } = person.value
  const side = sideOf(props.id, focus.value)
  return [
    { name: t.born, value: born || t.unknown, muted: !born },
    ...(died ? [{ name: t.died, value: died }] : []),
    { name: t.place, value: place || t.unknown, muted: !place },
    ...(side ? [{ name: t.side, value: sideName(side) }] : []),
    // empty while the details are on their way
    { name: t.src, value: details.value ? detail.value?.src || t.unknown : '', muted: !detail.value?.src },
  ]
})
const parents = computed(() => knownParents(props.id))
const siblings = computed(() => siblingsOf(props.id))
const partners = computed(() => partnersOf(props.id))
const children = computed(() => knownChildren(props.id))
const records = computed(() => [...(person.value.docs ?? [])].sort((a, b) => a[0].localeCompare(b[0])))

/** every place the information comes from, each with its address outside the site */
const sources = computed(() => {
  const { src, note, gradeWhy, link } = detail.value ?? {}
  // documents on the card, and those only named in its texts
  const named = `${src} ${note} ${gradeWhy}`.match(/\bdoc-[a-z0-9-]*[a-z0-9]/g) ?? []
  const keys = new Set([...records.value.map((entry) => entry[3]), ...named])
  const archived = [...keys].flatMap((key) => {
    const doc = key ? docDetails.value?.[key] : undefined
    if (!doc?.url) return []
    return [{ url: doc.url, title: `${docs[key!].title} · ${docs[key!].when ?? ''}`, ref: doc.ref }]
  })
  const press = (tree.press ?? []).flatMap((item) =>
    item.url && item.people?.includes(props.id)
      ? [{ url: item.url, title: item.title, ref: item.source }]
      : [],
  )
  return [...archived, ...(link ? [{ url: link, title: t.openDb, ref: undefined }] : []), ...press]
})

function centre() {
  closeAll()
  setFocus(props.id)
}
</script>

<template>
  <div v-if="hasImage(person.photo)" class="d-photo"><img :src="fullImage(person.photo)" alt="" /></div>
  <div class="d-head">
    <h2>
      {{ person.name }}<br /><em>{{ person.sur }}</em>
    </h2>
    <div class="rl">{{ relation(id, focus) }}</div>
  </div>
  <div class="d-body">
    <GradeChip :id="id" />
    <div class="gwhy">{{ detail?.gradeWhy ?? gradeReason(id) }}</div>
    <button v-if="id !== focus && isKnown(id)" class="d-ctr" type="button" @click="centre">
      {{ t.centreOn(firstName(id)) }}
    </button>

    <dl class="facts">
      <template v-for="fact in facts" :key="fact.name">
        <dt>{{ fact.name }}</dt>
        <dd :class="{ muted: fact.muted }">{{ fact.value }}</dd>
      </template>
    </dl>
    <div v-if="sources.length" class="dlist">
      <h5>{{ t.sourcesH }}</h5>
      <ul class="srcs">
        <li v-for="source in sources" :key="source.url">
          <a :href="source.url" target="_blank" rel="noopener">{{ source.title }} ↗</a>
          <small v-if="source.ref">{{ source.ref }}</small>
        </li>
      </ul>
    </div>
    <div v-if="detail?.note" class="note" v-html="detail.note" />
    <div v-if="detail?.ruledOut?.length" class="dlist">
      <h5>{{ t.ruledOut }}</h5>
      <ul class="srcs">
        <li v-for="candidate in detail.ruledOut" :key="candidate.who">
          <s>{{ candidate.who }}</s>
          <p>{{ candidate.why }}</p>
          <small v-if="candidate.url || candidate.src">
            <a v-if="candidate.url" :href="candidate.url" target="_blank" rel="noopener">{{ candidate.src || t.openSrc }} ↗</a>
            <template v-else>{{ candidate.src }}</template>
          </small>
        </li>
      </ul>
    </div>

    <ChipList v-if="parents.length" :title="t.parents" :ids="parents" />
    <ChipList
      v-if="siblings.length || siblingSearch(id)"
      :title="siblings.length ? `${t.siblings} · ${siblings.length}` : t.siblings"
      :ids="siblings"
      :sibling-of="id"
    >
      <SiblingSearch :id="id" />
    </ChipList>
    <ChipList v-if="partners.length" :title="t.partners" :ids="partners" />
    <ChipList v-if="children.length" :title="t.children" :ids="children" />

    <div v-if="records.length" class="dlist">
      <h5>{{ t.docsH }}</h5>
      <div v-for="([date, title, text, key], i) in records" :key="i" class="di">
        <time>{{ date }}</time>
        <div>
          <b>{{ title }}</b>
          <p v-if="text" v-html="text" />
          <DocThumb v-if="key && docs[key]" :doc-key="key" />
        </div>
      </div>
    </div>
  </div>
</template>
