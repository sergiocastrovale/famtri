<script setup lang="ts">
import { fullImage, hasImage, imageSize } from '../data/tree'
import type { Box } from '../types'

/** Only the handwriting of some boxes, enlarged, one strip under the other. */
defineProps<{ boxes: Box[]; label: string }>()

/** the strip in pixels of the image */
function strip([key, x0, y0, x1, y1]: Box) {
  const { width = 1, height = 1 } = imageSize(key)
  const [w, h] = [(x1 - x0) * width, (y1 - y0) * height]
  return { viewBox: `${x0 * width} ${y0 * height} ${w} ${h}`, style: { aspectRatio: `${w} / ${h}` } }
}
</script>

<template>
  <div class="crop" role="img" :aria-label="label" tabindex="0">
    <template v-for="(box, i) in boxes" :key="i">
      <svg v-if="hasImage(box[0])" v-bind="strip(box)">
        <image :href="fullImage(box[0])" v-bind="imageSize(box[0])" />
      </svg>
    </template>
  </div>
</template>
