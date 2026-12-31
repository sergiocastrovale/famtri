<script setup lang="ts">
import '../styles/card.css'
import { nextTick, onBeforeUnmount, onMounted, useTemplateRef, watch } from 'vue'
import { t } from '../i18n'
import { fullName } from '../lib/family'
import { closeCard, type Card } from '../stores/overlays'
import MoreSiblings from './MoreSiblings.vue'
import PersonCard from './PersonCard.vue'

const props = defineProps<{ card: Card }>()

const drawer = useTemplateRef('drawer')
const closeButton = useTemplateRef('closeButton')
const before = document.activeElement as HTMLElement | SVGElement | null

onMounted(() => closeButton.value?.focus({ preventScroll: true }))
onBeforeUnmount(() => {
  if (drawer.value?.contains(document.activeElement)) before?.focus({ preventScroll: true })
})
watch(
  () => props.card,
  async () => {
    await nextTick()
    drawer.value?.scrollTo(0, 0)
  },
)
</script>

<template>
  <aside ref="drawer" class="drawer" role="dialog" :aria-label="fullName(card.id)">
    <button ref="closeButton" class="close" type="button" :aria-label="t.close" @click="closeCard">✕</button>
    <PersonCard v-if="card.kind === 'person'" :id="card.id" />
    <MoreSiblings v-else :id="card.id" :ids="card.ids" :family="card.kind === 'family'" />
  </aside>
</template>
