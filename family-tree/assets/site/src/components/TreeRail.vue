<script setup lang="ts">
import { computed, type ShallowRef } from 'vue'
import type { ViewBox } from '../composables/usePanZoom'
import type { TreeLayout } from '../lib/treeLayout'

/**
 * The bar that names each generation. Its sections follow the tree as it moves and zooms.
 * It takes the viewBox as a ref so that only the bar is drawn again while dragging.
 */
const props = defineProps<{
  generations: TreeLayout['generations']
  box: Readonly<ShallowRef<ViewBox>>
  width: number
  height: number
}>()
defineEmits<{ go: [generation: TreeLayout['generations'][number]] }>()

const LARGEST = 12
const SMALLEST = 7
const LETTER = 0.68 // width of a capital, in font sizes

/** the whole name in a smaller size, else its first letters ("Und."), else nothing */
function fit(label: string, room: number) {
  const size = Math.min(LARGEST, room / (label.length * LETTER))
  if (size >= SMALLEST) return { text: label, size }
  const letters = Math.floor(room / (SMALLEST * LETTER)) - 1
  return { text: letters >= 3 ? `${label.slice(0, letters)}.` : '', size: SMALLEST }
}

const sections = computed(() => {
  const [, y, boxWidth, boxHeight] = props.box.value
  const scale = Math.min(props.width / boxWidth, props.height / boxHeight)
  const offset = (props.height - boxHeight * scale) / 2
  const onScreen = (value: number) => offset + (value - y) * scale
  const last = props.generations.length - 1
  return props.generations.flatMap((generation, i) => {
    // the oldest and the youngest reach the ends of the bar
    const top = i === last ? 0 : Math.max(0, onScreen(generation.top))
    const bottom = i === 0 ? props.height : Math.min(props.height, onScreen(generation.bottom))
    if (bottom <= top) return []
    const { text, size } = fit(generation.label, bottom - top - 4)
    return [{ ...generation, generation, text, top, height: bottom - top, size }]
  })
})
</script>

<template>
  <ol class="t-rail">
    <li
      v-for="section in sections"
      :key="section.label"
      :style="{ '--c': section.colour, top: `${section.top}px`, height: `${section.height}px` }"
    >
      <button
        type="button"
        :title="section.label"
        :aria-label="section.label"
        @click="$emit('go', section.generation)"
      >
        <span v-if="section.text" :style="{ fontSize: `${section.size}px` }">{{ section.text }}</span>
      </button>
    </li>
  </ol>
</template>
