<script setup lang="ts">
import PersonChip from './PersonChip.vue'

defineProps<{ title: string; ids: string[]; siblingOf?: string }>()
</script>

<template>
  <div class="dlist">
    <h5>{{ title }}</h5>
    <PersonChip v-for="id in ids" :key="id" :id="id" :sibling-of="siblingOf" />
    <slot />
  </div>
</template>
