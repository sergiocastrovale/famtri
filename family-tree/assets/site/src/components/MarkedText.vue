<script setup lang="ts">
import { computed } from 'vue'
import { t } from '../i18n'
import { parseMarks } from '../lib/text'

/** A transcription line; the names in it carry their role, and a [?] with a known doubt can be opened. */
const props = defineProps<{ line: string; highlight: string | null; doubts?: number[]; open?: number | null }>()
const emit = defineEmits<{ doubt: [number: number] }>()

const UNREAD = '[?]'
/** each [?] gets its number in the line, as in marks.doubts */
const parts = computed(() => {
  let number = 0
  return parseMarks(props.line).map((part) => {
    const pieces = part.text.split(UNREAD).map((text, i) => ({ text, doubt: i ? number++ : null }))
    number += (part.role ?? '').split(UNREAD).length - 1
    return { ...part, pieces }
  })
})
</script>

<template>
  <component
    :is="part.role === undefined ? 'span' : 'mark'"
    v-for="(part, i) in parts"
    :key="i"
    :data-t="part.role"
    :class="{ hl: part.role !== undefined && highlight && part.text.startsWith(highlight) }"
  >
    <template v-for="(piece, j) in part.pieces" :key="j">
      <template v-if="piece.doubt !== null">
        <button
          v-if="doubts?.includes(piece.doubt)"
          class="doubt"
          type="button"
          :aria-label="t.doubt.open"
          :aria-expanded="open === piece.doubt"
          @click.stop="emit('doubt', piece.doubt)"
        >
          [?]</button
        ><template v-else>[?]</template>
      </template>
      <template v-if="piece.text">{{ piece.text }}</template>
    </template>
  </component>
</template>
