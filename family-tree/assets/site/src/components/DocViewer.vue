<script setup lang="ts">
import '../styles/viewer.css'
import { computed, nextTick, onBeforeUnmount, onMounted, ref, useTemplateRef, watch } from 'vue'
import { hasImage, useDocDetails } from '../data/tree'
import { t } from '../i18n'
import { docs, docYear, peopleIn } from '../lib/docs'
import { fullName, people } from '../lib/family'
import { relation } from '../lib/relations'
import { parseMarks } from '../lib/text'
import { focus } from '../stores/focus'
import { closeDoc, openDoc, openPerson, searchOpen, viewerKeys } from '../stores/overlays'
import type { Box } from '../types'
import ScanImage from './ScanImage.vue'
import TextLine from './TextLine.vue'

const props = defineProps<{ docKey: string }>()

const details = useDocDetails()
const doc = computed(() => ({ ...docs[props.docKey], ...details.value?.[props.docKey] }))
const marks = computed(() => doc.value.marks)
/** the images of the document: first the pages the entry is on, in reading order */
const pages = computed(() => {
  const entry = (marks.value?.entry ?? []).map(([key]) => key)
  const all = [...new Set([...entry, props.docKey, ...(doc.value.imgs ?? [])])].filter(hasImage)
  // nothing to show: say so once
  return all.length ? all : [props.docKey]
})
const chosen = ref<string | null>(null)
const page = computed(() => (chosen.value && pages.value.includes(chosen.value) ? chosen.value : pages.value[0]))

/** the transcription lines and margin notes, with where they are on the scan */
type Field = 'lines' | 'margin'
const textOf = (field: Field) =>
  (doc.value[field] ?? []).map((line, i) => ({
    id: `${field}.${i}`,
    line,
    boxes: marks.value?.[field]?.[i] ?? [],
    doubts: (marks.value?.doubts ?? []).filter(({ at }) => at[0] === field && at[1] === i),
  }))
const body = computed(() => textOf('lines'))
const margin = computed(() => textOf('margin'))
const located = computed(() => [...body.value, ...margin.value].filter((line) => line.boxes.length))

/** the open line, and which [?] of it */
const open = ref<{ id: string; doubt: number | null } | null>(null)
const lit = computed<Box[]>(() => {
  const line = [...body.value, ...margin.value].find(({ id }) => id === open.value?.id)
  const doubt = line?.doubts.find(({ at }) => at[2] === open.value?.doubt)
  return doubt?.boxes?.length ? doubt.boxes : (line?.boxes ?? [])
})
const here = (boxes?: Box[]) => (boxes ?? []).filter(([key]) => key === page.value)
const litHere = computed(() => here(lit.value))
const entryHere = computed(() => here(marks.value?.entry))
const linesHere = computed(() =>
  located.value.map(({ id, boxes }) => ({ id, boxes: here(boxes) })).filter(({ boxes }) => boxes.length),
)
/** open a line, or one of its doubts; again closes it */
function toggle(id: string, doubt: number | null = null) {
  const same = open.value?.id === id && open.value.doubt === doubt
  open.value = same ? null : { id, doubt }
  if (!same && lit.value.length) chosen.value = lit.value[0][0]
}
/** a line clicked on the scan: the text follows, the page stays */
async function pick(id: string) {
  open.value = { id, doubt: null }
  await nextTick()
  textPanel.value?.querySelector('li.open')?.scrollIntoView({ block: 'nearest', behavior: 'smooth' })
}
const position = computed(() => viewerKeys.value.indexOf(props.docKey))

/** the names tagged in the transcription, each once */
const names = computed(() => {
  const found = new Map<string, string>()
  for (const line of [...(doc.value.lines ?? []), ...(doc.value.margin ?? [])]) {
    for (const { text, role } of parseMarks(line))
      if (role !== undefined && !found.has(text)) found.set(text, role)
  }
  return [...found]
})
const inTree = computed(() => peopleIn(props.docKey))
const related = computed(() => {
  const keys = inTree.value.flatMap((id) => (people[id].docs ?? []).map((entry) => entry[3]))
  return [...new Set(keys)].filter((key) => key && key !== props.docKey && docs[key]).slice(0, 6) as string[]
})

const compared = ref<string | null>(null)
const highlight = ref<string | null>(null)
const textPanel = useTemplateRef('textPanel')
watch(
  () => props.docKey,
  () => {
    compared.value = null
    highlight.value = null
    chosen.value = null
    open.value = null
    textPanel.value?.scrollTo(0, 0)
  },
)
async function showName(name: string) {
  highlight.value = name.slice(0, 12)
  const line = located.value.find((item) => item.line.includes(`[[${name}|`))
  if (line && open.value?.id !== line.id) toggle(line.id)
  await nextTick()
  textPanel.value?.querySelector('mark.hl')?.scrollIntoView({ block: 'center', behavior: 'smooth' })
}

function step(by: number) {
  const keys = viewerKeys.value
  if (position.value >= 0) openDoc(keys[(position.value + by + keys.length) % keys.length])
}
function onKey(event: KeyboardEvent) {
  if (searchOpen.value) return
  if (event.key === 'ArrowRight') step(1)
  else if (event.key === 'ArrowLeft') step(-1)
}
onMounted(() => addEventListener('keydown', onKey))
onBeforeUnmount(() => removeEventListener('keydown', onKey))
</script>

<template>
  <div class="dv" role="dialog" :aria-label="doc.title">
    <button class="dv-x" type="button" :aria-label="t.close" @click="closeDoc">✕</button>

    <div v-if="compared" class="dv-img two">
      <div class="cap">{{ doc.title }}</div>
      <div class="cap">
        {{ docs[compared].title }}<button type="button" @click="compared = null">{{ t.closeCmp }}</button>
      </div>
      <ScanImage :key="page" :image-key="page" :alt="doc.title" :entry="entryHere" :lit="litHere" />
      <ScanImage :key="compared" :image-key="compared" :alt="docs[compared].title" />
    </div>
    <div v-else class="dv-img">
      <div v-if="pages.length > 1" class="dv-pages">
        <button
          v-for="(key, i) in pages"
          :key="key"
          type="button"
          :aria-pressed="key === page"
          @click="chosen = key"
        >
          {{ t.imageN(i + 1) }}
        </button>
      </div>
      <ScanImage
        :key="page"
        :image-key="page"
        :alt="doc.title"
        :entry="entryHere"
        :lines="linesHere"
        :lit="litHere"
        @pick="pick"
      />
    </div>

    <div ref="textPanel" class="dv-tx">
      <div v-if="position >= 0" class="dv-nav">
        <button type="button" :aria-label="t.previous" @click="step(-1)">‹</button>
        <span>{{ String(position + 1).padStart(3, '0') }} / {{ viewerKeys.length }}</span>
        <button type="button" :aria-label="t.next" @click="step(1)">›</button>
      </div>
      <h3>{{ doc.title }}</h3>
      <div class="w">{{ doc.when }}</div>
      <template v-if="details">
        <div v-if="doc.plain" class="pl" v-html="doc.plain" />
        <template v-if="doc.lines?.length">
          <div class="w">{{ t.transcription }}</div>
          <p v-if="located.length" class="tip">{{ t.seeHandTip }}</p>
          <ol class="tl">
            <TextLine
              v-for="(item, i) in body"
              :key="item.id"
              v-bind="item"
              :number="i + 1"
              :highlight="highlight"
              :open="open?.id === item.id"
              :doubt="open?.id === item.id ? open.doubt : null"
              @toggle="toggle(item.id)"
              @doubt="toggle(item.id, $event)"
            />
          </ol>
        </template>
        <div v-if="margin.length" class="mg">
          <b>{{ t.margin }}</b>
          <ol class="tl">
            <TextLine
              v-for="(item, i) in margin"
              :key="item.id"
              v-bind="item"
              :number="i + 1"
              :highlight="highlight"
              :open="open?.id === item.id"
              :doubt="open?.id === item.id ? open.doubt : null"
              @toggle="toggle(item.id)"
              @doubt="toggle(item.id, $event)"
            />
          </ol>
        </div>
        <div class="ref">
          {{ t.ref }}: {{ doc.ref }}
          <template v-if="doc.page">
            · <b>{{ t.pageK }} {{ doc.page }}</b>
          </template>
          <br />
          <a v-if="doc.url" :href="doc.url" target="_blank" rel="noopener">{{ t.openSrc }}</a>
          <template v-if="doc.viewer">
            · <a :href="doc.viewer" target="_blank" rel="noopener">{{ t.openBook }}</a>
          </template>
          <template v-if="doc.files?.length">
            <br /><span class="files">{{ t.filesK }}: {{ doc.files.join(' · ') }}</span>
          </template>
        </div>
      </template>

      <template v-if="inTree.length">
        <h5>{{ t.inTree }}</h5>
        <div class="dv-who">
          <button v-for="id in inTree" :key="id" type="button" class="tree-person" @click="openPerson(id)">
            {{ fullName(id) }}<small>{{ relation(id, focus) }}</small>
          </button>
        </div>
      </template>
      <template v-if="names.length">
        <h5>{{ t.whoAppears }}</h5>
        <div class="dv-who">
          <button v-for="[name, role] in names" :key="name" type="button" @click="showName(name)">
            {{ name }}<small>{{ role }}</small>
          </button>
        </div>
      </template>
      <template v-if="related.length">
        <h5>{{ t.compare }}</h5>
        <div class="dv-cmp">
          <button v-for="key in related" :key="key" type="button" @click="compared = key">
            {{ docYear(key) }} · {{ docs[key].title }}
          </button>
        </div>
      </template>
    </div>
  </div>
</template>
