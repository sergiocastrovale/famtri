<script setup lang="ts">
import { ref, watch } from 'vue'
import { fullImage, hasImage, imageSize } from '../data/tree'
import { t } from '../i18n'

/** A full document page; click to zoom. */
const props = defineProps<{ imageKey: string; alt?: string }>()
const big = ref(false)
const failed = ref(false)
watch(
  () => props.imageKey,
  () => (big.value = failed.value = false),
)
</script>

<template>
  <img
    v-if="hasImage(imageKey) && !failed"
    :key="imageKey"
    :src="fullImage(imageKey)"
    v-bind="imageSize(imageKey)"
    :alt="alt ?? ''"
    :class="{ big }"
    @click="big = !big"
    @error="failed = true"
  />
  <p v-else class="unavailable">{{ t.unavailable }}</p>
</template>
