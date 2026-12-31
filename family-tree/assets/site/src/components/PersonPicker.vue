<script setup lang="ts">
import { computed, ref } from 'vue'
import { tree } from '../data/tree'
import { t } from '../i18n'
import {
  firstName,
  fullName,
  isKnown,
  knownChildren,
  knownParents,
  partnersOf,
  people,
  root,
  shortName,
  siblingsOf,
} from '../lib/family'
import { relation } from '../lib/relations'
import { plain } from '../lib/text'
import { focus, setFocus } from '../stores/focus'
import { pickerOpen } from '../stores/overlays'
import OverlayPanel from './OverlayPanel.vue'

/** Choose who goes in the centre. */
const MAX_RESULTS = 60
const everyone = Object.keys(people).filter(isKnown)
const query = ref('')

function suggested(): [string, string[]][] {
  if (tree.groups) return tree.groups.map(([title, ids]) => [title, ids.filter(isKnown)])
  const twoUp = (id: string) => [...knownParents(id), ...knownParents(id).flatMap(knownParents)]
  return [
    [t.g_you, [root, ...partnersOf(root), ...siblingsOf(root), ...knownChildren(root)]],
    [t.g_par, twoUp(root)],
    ...partnersOf(root).map((id): [string, string[]] => [t.g_other(firstName(id)), twoUp(id)]),
  ]
}
const groups = suggested()
  .map(([title, ids]) => ({ title, ids: [...new Set(ids)] }))
  .filter((group) => group.ids.length)
const others = everyone.length - new Set(groups.flatMap((group) => group.ids)).size

const shown = computed(() => {
  const words = plain(query.value.trim())
  if (!words) return groups
  const ids = everyone.filter((id) => plain(`${fullName(id)} ${people[id].role ?? ''}`).includes(words))
  return [{ title: ids.length ? '' : t.pickNone, ids: ids.slice(0, MAX_RESULTS) }]
})

function pick(id: string) {
  pickerOpen.value = false
  setFocus(id)
}
</script>

<template>
  <OverlayPanel v-model="query" right :placeholder="t.pickPh(everyone.length)" @close="pickerOpen = false">
    <template #head>
      <div class="ovl-h">
        {{ t.pick_h }}<small>{{ t.pick_s }}</small>
      </div>
    </template>
    <template v-for="group in shown" :key="group.title">
      <div v-if="group.title" class="ovl-g">{{ group.title }}</div>
      <button v-for="id in group.ids" :key="id" type="button" :class="{ on: id === focus }" @click="pick(id)">
        <span
          ><b>{{ shortName(id) }}</b
          ><small>{{ relation(id, root) }}</small></span
        >
      </button>
    </template>
    <div v-if="!query.trim() && others > 0" class="ovl-g">{{ t.pickMore(others) }}</div>
  </OverlayPanel>
</template>
