<script setup lang="ts">
import { parseMarks } from '../lib/text'

/** A transcription line; the names in it carry their role. */
defineProps<{ line: string; highlight: string | null }>()
</script>

<template>
  <template v-for="(part, i) in parseMarks(line)" :key="i">
    <mark
      v-if="part.role !== undefined"
      :data-t="part.role"
      :class="{ hl: highlight && part.text.startsWith(highlight) }"
      >{{ part.text }}</mark
    >
    <template v-else>{{ part.text }}</template>
  </template>
</template>
