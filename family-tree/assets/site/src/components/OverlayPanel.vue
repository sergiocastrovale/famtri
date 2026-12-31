<script setup lang="ts">
import '../styles/overlay.css'
import { onMounted, useTemplateRef } from 'vue'

/** A box with a search field over the page; clicking outside closes it. */
defineProps<{ placeholder: string; right?: boolean }>()
const emit = defineEmits<{ close: [] }>()
const query = defineModel<string>({ required: true })

const input = useTemplateRef('input')
onMounted(() => input.value?.focus())
</script>

<template>
  <div class="ovl" :class="{ right }" @click.self="emit('close')">
    <div class="ovl-box" role="dialog" :aria-label="placeholder">
      <slot name="head" />
      <input ref="input" v-model="query" type="search" autocomplete="off" :placeholder="placeholder" />
      <div class="ovl-r"><slot /></div>
    </div>
  </div>
</template>
