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
import MarkedText from './MarkedText.vue'
import ScanImage from './ScanImage.vue'

const props = defineProps<{ docKey: string }>()

const details = useDocDetails()
const doc = computed(() => ({ ...docs[props.docKey], ...details.value?.[props.docKey] }))
const pages = computed(() => {
  const all = [props.docKey, ...(doc.value.imgs ?? []).filter((key) => key !== props.docKey)]
  // nothing to show: say so once
  return all.some(hasImage) ? all : [props.docKey]
})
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
    textPanel.value?.scrollTo(0, 0)
  },
)
async function showName(name: string) {
  highlight.value = name.slice(0, 12)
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
      <ScanImage :image-key="docKey" />
      <ScanImage :image-key="compared" />
    </div>
    <div v-else class="dv-img">
      <template v-for="(key, i) in pages" :key="key">
        <ScanImage :image-key="key" :alt="i ? '' : doc.title" :class="{ 'dv-extra': i }" />
        <div v-if="!i && pages.length > 1" class="dv-cap">{{ t.fullPage }}</div>
      </template>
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
          <ol>
            <li v-for="(line, i) in doc.lines" :key="i">
              <MarkedText :line="line" :highlight="highlight" />
            </li>
          </ol>
        </template>
        <div v-if="doc.margin?.length" class="mg">
          <b>{{ t.margin }}:</b>
          <template v-for="(line, i) in doc.margin" :key="i">
            {{ i ? ' · ' : ' ' }}<MarkedText :line="line" :highlight="highlight" />
          </template>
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
