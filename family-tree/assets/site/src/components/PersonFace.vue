<script setup lang="ts">
import { hasImage, thumbImage } from '../data/tree'
import { people } from '../lib/family'

defineProps<{ id: string }>()
</script>

<template>
  <img v-if="hasImage(people[id].photo)" :src="thumbImage(people[id].photo!)" alt="" loading="lazy" />
  <i v-else>{{ people[id].name[0] || '?' }}</i>
</template>
