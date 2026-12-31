<script setup lang="ts">
import { ref, watch } from 'vue'
import { hasImage, imageSize, thumbImage } from '../data/tree'
import { t } from '../i18n'
import { docs } from '../lib/docs'
import { openDoc } from '../stores/overlays'

/** Small picture of a document; opens the document. */
const props = defineProps<{ docKey: string }>()
const failed = ref(false)
watch(
  () => props.docKey,
  () => (failed.value = false),
)
</script>

<template>
  <button class="thumb" type="button" @click="openDoc(docKey)">
    <img
      v-if="hasImage(docKey) && !failed"
      :src="thumbImage(docKey)"
      v-bind="imageSize(docKey)"
      :alt="docs[docKey].title"
      loading="lazy"
      decoding="async"
      @error="failed = true"
    />
    <span v-else class="unavailable">{{ t.unavailable }}</span>
  </button>
</template>
