<script setup lang="ts">
import { computed, defineAsyncComponent, onMounted, onBeforeUnmount } from 'vue'
import { useRoute } from 'vue-router'
import AppHeader from './components/AppHeader.vue'
import { tree } from './data/tree'
import { card, closeCard, closeTop, openDocKey, pickerOpen, searchOpen } from './stores/overlays'

// nothing here is needed for the first screen
const CardDrawer = defineAsyncComponent(() => import('./components/CardDrawer.vue'))
const DocViewer = defineAsyncComponent(() => import('./components/DocViewer.vue'))
const PersonPicker = defineAsyncComponent(() => import('./components/PersonPicker.vue'))
const SearchPalette = defineAsyncComponent(() => import('./components/SearchPalette.vue'))

const route = useRoute()
const isTree = computed(() => route.name === 'tree')

function onKey(event: KeyboardEvent) {
  if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
    event.preventDefault()
    searchOpen.value = !searchOpen.value
  } else if (event.key === 'Escape') closeTop()
}
onMounted(() => addEventListener('keydown', onKey))
onBeforeUnmount(() => removeEventListener('keydown', onKey))
</script>

<template>
  <div class="app" :class="{ 'is-tree': isTree, 'is-map': route.name === 'map', 'is-open': card }">
    <AppHeader />
    <main>
      <RouterView v-slot="{ Component }">
        <KeepAlive><component :is="Component" /></KeepAlive>
      </RouterView>
    </main>
    <footer v-if="tree.footer" class="foot wrap" v-html="tree.footer" />

    <Transition name="fade"><div v-if="card" class="scrim" @click="closeCard" /></Transition>
    <Transition name="drawer"><CardDrawer v-if="card" :card="card" /></Transition>
    <DocViewer v-if="openDocKey" :doc-key="openDocKey" />
    <PersonPicker v-if="pickerOpen" />
    <SearchPalette v-if="searchOpen" />
  </div>
</template>
