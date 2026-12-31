<script setup lang="ts">
import '../styles/documents.css'
import { computed, onActivated, onDeactivated, ref, watch } from 'vue'
import DocThumb from '../components/DocThumb.vue'
import PageSection from '../components/PageSection.vue'
import { useDocDetails } from '../data/tree'
import { t } from '../i18n'
import type { DocType } from '../types'
import { docKeys, docs, docType, docYear, peopleIn } from '../lib/docs'
import { firstName, fullName, root } from '../lib/family'
import { plain } from '../lib/text'
import { extended, focusName, isDocHidden, isRoot, scope, setFocus } from '../stores/focus'
import { openDoc, wallKeys } from '../stores/overlays'

const type = ref<'all' | DocType>('all')
const query = ref('')

/** the summaries take part in the search; they come with the document texts */
const details = useDocDetails()
const words = computed(
  () =>
    new Map(
      docKeys.map((key) => {
        const { title, when } = docs[key]
        return [
          key,
          plain([title, when, details.value?.[key]?.plain, ...peopleIn(key).map(fullName)].join(' ')),
        ]
      }),
    ),
)
const inScope = computed(() =>
  docKeys.filter(
    (key) => !isDocHidden(key) && (isRoot.value || peopleIn(key).some((id) => scope.value.has(id))),
  ),
)
const shown = computed(() => {
  const wanted = plain(query.value.trim())
  return inScope.value.filter(
    (key) =>
      (type.value === 'all' || docType(key) === type.value) &&
      (!wanted || words.value.get(key)!.includes(wanted)),
  )
})

// the viewer steps through what the wall shows, while the wall is the open page
let active = true
const share = () => (wallKeys.value = active ? shown.value : docKeys)
watch(shown, share, { immediate: true })
onActivated(() => {
  active = true
  share()
})
onDeactivated(() => {
  active = false
  share()
})
</script>

<template>
  <PageSection :title="t.nav.docs">
    <template #beside>
      <span class="count">{{ t.ofN(shown.length, inScope.length) }}</span>
    </template>
    <p v-if="!isRoot" class="scopenote">
      {{ t.dwScope(focusName, extended) }}
      <button class="scb" type="button" @click="setFocus(root)">{{ t.backTo(firstName(root)) }}</button>
    </p>
    <div class="segs">
      <button
        v-for="[key, label] in t.dtypes"
        :key="key"
        type="button"
        :class="{ on: type === key }"
        @click="type = key"
      >
        {{ label }}
      </button>
      <input v-model="query" type="search" :placeholder="t.dwPh" :aria-label="t.dwPh" />
    </div>
    <div v-if="shown.length" class="dwall">
      <figure v-for="key in shown" :key="key">
        <DocThumb :doc-key="key" />
        <figcaption @click="openDoc(key)">
          <b>{{ docYear(key) }}</b>{{ docs[key].title }}
        </figcaption>
      </figure>
    </div>
    <p v-else class="empty">—</p>
  </PageSection>
</template>
