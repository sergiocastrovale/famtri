<script setup lang="ts">
import { computed } from 'vue'
import { t } from '../i18n'
import { gradeOf } from '../lib/grade'

const props = defineProps<{ id: string }>()
const grade = computed(() => gradeOf(props.id))
</script>

<template>
  <span class="chip" :class="grade">{{ t.grade[grade] }}</span>
</template>
