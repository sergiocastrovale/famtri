<script setup lang="ts">
import { computed } from 'vue'
import { t } from '../i18n'
import type { Box, Doubt } from '../types'
import MarkedText from './MarkedText.vue'
import ScanCrop from './ScanCrop.vue'

/** One line of the transcription or of the margin. Open, it shows its handwriting underneath. */
const props = defineProps<{
  line: string
  number: number
  highlight: string | null
  boxes?: Box[]
  doubts: Doubt[]
  open: boolean
  /** which [?] of the line is open */
  doubt: number | null
}>()
const emit = defineEmits<{ toggle: []; doubt: [number: number] }>()

const located = computed(() => !!props.boxes?.length)
const shown = computed(() => props.doubts.find((doubt) => doubt.at[2] === props.doubt))

/** a click on the text does the same as the button, unless the reader was selecting words */
function onText() {
  if (located.value && !getSelection()?.toString()) emit('toggle')
}
</script>

<template>
  <li :class="{ located, open }">
    <button
      v-if="located"
      class="ln"
      type="button"
      :aria-label="t.seeHand(number)"
      :title="t.seeHand(number)"
      :aria-expanded="open"
      @click="emit('toggle')"
    >
      {{ number }}
    </button>
    <span v-else class="ln">{{ number }}</span>
    <div @click="onText">
      <MarkedText
        :line="line"
        :highlight="highlight"
        :doubts="doubts.map((item) => item.at[2])"
        :open="doubt"
        @doubt="emit('doubt', $event)"
      />
    </div>
    <div v-if="shown" class="reading">
      <ScanCrop v-if="shown.boxes?.length" class="word" :boxes="shown.boxes" :label="t.doubt.open" />
      <p v-if="shown.reading">{{ t.doubt.reading }}: <b>{{ shown.reading }}</b></p>
      <p v-if="shown.other">{{ t.doubt.other }}: <b>{{ shown.other }}</b></p>
      <p v-if="shown.sure">{{ t.doubt.sure }}: {{ t.doubt.levels[shown.sure] }}</p>
    </div>
    <ScanCrop v-else-if="open && boxes" :boxes="boxes" :label="t.seeHand(number)" />
  </li>
</template>
