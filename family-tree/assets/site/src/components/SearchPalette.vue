<script setup lang="ts">
import { computed, nextTick, ref, useTemplateRef, watch } from 'vue'
import { t } from '../i18n'
import { docs, docYear } from '../lib/docs'
import { fullName, isKnown, people, root } from '../lib/family'
import { relation } from '../lib/relations'
import { plain } from '../lib/text'
import { pageNames, router } from '../router'
import { closeAll, openDoc, openPerson, searchOpen } from '../stores/overlays'
import OverlayPanel from './OverlayPanel.vue'

interface Item {
  id: string
  title: string
  note: string
  words: string
  open: () => void
}
const MAX_RESULTS = 40

const pages = pageNames.map((name): Item => ({
  id: name,
  title: t.nav[name],
  note: t.section,
  words: plain(t.nav[name]),
  open: () => {
    closeAll()
    router.push({ name, params: { person: '' }, query: router.currentRoute.value.query })
  },
}))
const persons = Object.keys(people)
  .filter(isKnown)
  .map((id): Item => ({
    id,
    title: fullName(id),
    note: relation(id, root),
    words: plain(`${fullName(id)} ${people[id].place ?? ''}`),
    open: () => openPerson(id),
  }))
const documents = Object.entries(docs).map(([key, doc]): Item => ({
  id: key,
  title: doc.title,
  note: `${docYear(key) ?? ''} · ${t.docWord}`,
  words: plain(`${doc.title} ${doc.when ?? ''}`),
  open: () => openDoc(key),
}))

const query = ref('')
const selected = ref(0)
const results = computed(() => {
  const words = plain(query.value.trim())
  if (!words) return pages
  return [...pages, ...persons, ...documents]
    .filter((item) => item.words.includes(words))
    .slice(0, MAX_RESULTS)
})
watch(results, () => (selected.value = 0))

function choose(item?: Item) {
  if (!item) return
  searchOpen.value = false
  item.open()
}
const list = useTemplateRef('list')
async function move(by: number) {
  selected.value = Math.max(0, Math.min(results.value.length - 1, selected.value + by))
  await nextTick()
  list.value?.querySelector('.sel')?.scrollIntoView({ block: 'nearest' })
}
</script>

<template>
  <OverlayPanel
    v-model="query"
    :placeholder="t.searchPh"
    @close="searchOpen = false"
    @keydown.down.prevent="move(1)"
    @keydown.up.prevent="move(-1)"
    @keydown.enter.prevent="choose(results[selected])"
  >
    <div ref="list">
      <button
        v-for="(item, i) in results"
        :key="item.id"
        type="button"
        :class="{ sel: i === selected }"
        @click="choose(item)"
      >
        <span
          ><b>{{ item.title }}</b
          ><small>{{ item.note }}</small></span
        >
      </button>
      <div v-if="!results.length" class="ovl-g">{{ t.nothing }}</div>
    </div>
  </OverlayPanel>
</template>
