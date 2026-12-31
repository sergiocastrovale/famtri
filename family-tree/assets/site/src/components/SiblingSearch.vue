<script setup lang="ts">
import { computed } from 'vue'
import { t } from '../i18n'
import { siblingSearch } from '../lib/family'

/** How far the search for this person's siblings went. */
const props = defineProps<{ id: string }>()
const search = computed(() => siblingSearch(props.id))
</script>

<template>
  <p v-if="search" class="sibst">{{ t.sibSt[search[0]] }} {{ search[1] }}</p>
</template>
