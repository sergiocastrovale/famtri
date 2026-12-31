<script setup lang="ts">
import { computed } from 'vue'
import { t } from '../i18n'
import { fullName, isFemale, pathUp } from '../lib/family'
import { relation } from '../lib/relations'
import { focus, focusName, isRoot } from '../stores/focus'

/** How the person of a story reaches the person in the centre, in one sentence. */
const props = defineProps<{ id: string }>()

const sentence = computed(() => {
  if (props.id === focus.value) return t.viaSelf(isRoot.value, focusName.value)
  const [what, side] = relation(props.id, focus.value).split(' · ')
  if (!what && !pathUp(focus.value, props.id)) return ''
  return `${t.viaIs(fullName(props.id), what, isRoot.value, focusName.value, isFemale(props.id), side)}.`
})
</script>

<template>
  <div v-if="sentence" class="via">
    <b>{{ t.viaH(isRoot, focusName) }}</b>{{ sentence }}
  </div>
</template>
