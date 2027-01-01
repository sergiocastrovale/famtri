<script setup lang="ts">
import { computed, onMounted, ref, useId, useTemplateRef, watch } from 'vue'
import { usePanZoom, type ViewBox } from '../composables/usePanZoom'
import { fullImage, hasImage, imageSize } from '../data/tree'
import { t } from '../i18n'
import type { Box } from '../types'

/**
 * A full document page: drag, wheel, pinch, double-click. What is outside the entry is dimmed and
 * the lines of the transcription can be clicked. The parent gives it a new :key for each image.
 */
const props = defineProps<{
  imageKey: string
  alt?: string
  /** the boxes of the entry on this page */
  entry?: Box[]
  /** the boxes of each transcription line on this page */
  lines?: { id: string; boxes: Box[] }[]
  /** what to light and bring into view */
  lit?: Box[]
}>()
const emit = defineEmits<{ pick: [id: string] }>()

/** room around what is brought into view, and the least of the page shown */
const MARGIN = 0.02
const CLOSEST = 0.16

const svg = useTemplateRef<SVGSVGElement>('svg')
const { start, show, zoom } = usePanZoom(svg)
const failed = ref(false)
const maskId = useId()

const width = computed(() => imageSize(props.imageKey).width ?? 1)
const height = computed(() => imageSize(props.imageKey).height ?? 1)
const whole = computed<ViewBox>(() => [0, 0, width.value, height.value])
const rect = ([, x0, y0, x1, y1]: Box) => ({
  x: x0 * width.value,
  y: y0 * height.value,
  width: (x1 - x0) * width.value,
  height: (y1 - y0) * height.value,
})
const clear = computed(() =>
  props.entry?.length ? [...props.entry, ...(props.lines ?? []).flatMap((line) => line.boxes)] : [],
)

function showBoxes(boxes: Box[]) {
  const x0 = Math.min(...boxes.map((box) => box[1])) - MARGIN
  const y0 = Math.min(...boxes.map((box) => box[2])) - MARGIN
  const x1 = Math.max(...boxes.map((box) => box[3])) + MARGIN
  const y1 = Math.max(...boxes.map((box) => box[4])) + MARGIN
  const wide = Math.max(CLOSEST, x1 - x0)
  show([((x0 + x1 - wide) / 2) * width.value, y0 * height.value, wide * width.value, (y1 - y0) * height.value])
}
const showLit = () => props.lit?.length && showBoxes(props.lit)

onMounted(() => {
  start(whole.value, whole.value)
  showLit()
})
watch(() => props.lit, showLit)
</script>

<template>
  <div class="scan">
    <template v-if="hasImage(imageKey) && !failed">
      <svg ref="svg" role="img" :aria-label="alt">
        <image :href="fullImage(imageKey)" :width="width" :height="height" @error="failed = true" />
        <template v-if="clear.length">
          <mask :id="maskId" maskUnits="userSpaceOnUse" x="0" y="0" :width="width" :height="height">
            <rect :width="width" :height="height" fill="#fff" />
            <rect v-for="(box, i) in clear" :key="i" v-bind="rect(box)" fill="#000" />
          </mask>
          <rect class="dim" :width="width" :height="height" :mask="`url(#${maskId})`" />
        </template>
        <g v-for="line in lines" :key="line.id" class="line" @click="emit('pick', line.id)">
          <rect v-for="(box, i) in line.boxes" :key="i" v-bind="rect(box)" />
        </g>
        <g class="lit"><rect v-for="(box, i) in lit" :key="i" v-bind="rect(box)" /></g>
      </svg>
      <div class="scan-tools">
        <button type="button" :aria-label="t.zoomOut" @click="zoom(1 / 1.6)">−</button>
        <button type="button" :aria-label="t.zoomIn" @click="zoom(1.6)">+</button>
        <button v-if="entry?.length" type="button" @click="showBoxes(entry)">{{ t.seeEntry }}</button>
        <button type="button" @click="show(whole)">{{ t.fullPage }}</button>
      </div>
    </template>
    <p v-else class="unavailable">{{ t.unavailable }}</p>
  </div>
</template>
