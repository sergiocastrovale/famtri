<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { t } from '../i18n'
import { pageNames } from '../router'
import { extended, focusName, isRoot, setExtended } from '../stores/focus'
import { pickerOpen, searchOpen } from '../stores/overlays'

const route = useRoute()
const scopes = [false, true]

/** the menu behind the hamburger, on narrow screens */
const open = ref(false)
const close = () => (open.value = false)
watch(() => route.fullPath, close)

function onKey(event: KeyboardEvent) {
  if (event.key === 'Escape') close()
}
function onPointer(event: PointerEvent) {
  if (!(event.target as Element).closest('.who-items, .burger, .menu-scrim')) close()
}
onMounted(() => {
  addEventListener('keydown', onKey)
  addEventListener('pointerdown', onPointer, true)
})
onBeforeUnmount(() => {
  removeEventListener('keydown', onKey)
  removeEventListener('pointerdown', onPointer, true)
})
</script>

<template>
  <header class="who">
    <!-- it closes on click, not on press, so the tap does not reach what is underneath -->
    <Transition name="fade"><div v-if="open" class="menu-scrim" @click="close" /></Transition>
    <div class="who-in">
      <div id="who-items" class="who-items" :class="{ open }">
        <nav class="menu">
          <RouterLink
            v-for="name in pageNames"
            :key="name"
            :to="{ name, params: { person: '' }, query: route.query }"
            active-class="on"
            >{{ t.nav[name] }}</RouterLink
          >
        </nav>
        <button
          class="pill"
          :class="{ other: !isRoot }"
          type="button"
          aria-haspopup="dialog"
          @click="(close(), (pickerOpen = true))"
        >
          <span>{{ focusName }}</span>
          <svg viewBox="0 0 20 20" width="20" height="20" aria-hidden="true">
            <path
              d="M4 7l6 6 6-6"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
              stroke-linecap="round"
              stroke-linejoin="round"
            />
          </svg>
        </button>
        <button class="srch" type="button" :aria-label="t.search" @click="(close(), (searchOpen = true))">
          <svg viewBox="0 0 20 20" width="15" height="15" aria-hidden="true">
            <circle cx="8.5" cy="8.5" r="6" fill="none" stroke="currentColor" stroke-width="1.6" />
            <path d="M13 13l5 5" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" />
          </svg>
          <span>{{ t.search }}</span>
          <kbd>⌘K</kbd>
        </button>
      </div>
      <div class="extsw" role="group" :aria-label="t.extL">
        <button
          v-for="on in scopes"
          :key="+on"
          type="button"
          :title="t.extT[+on]"
          :aria-pressed="on === extended"
          @click="setExtended(on)"
        >
          {{ t.ext[+on] }}
        </button>
      </div>
      <button
        class="burger"
        type="button"
        :aria-label="t.menu"
        :aria-expanded="open"
        aria-controls="who-items"
        @click="open = !open"
      >
        <svg viewBox="0 0 20 20" width="20" height="20" aria-hidden="true">
          <path
            :d="open ? 'M5 5l10 10M15 5L5 15' : 'M3 5h14M3 10h14M3 15h14'"
            fill="none"
            stroke="currentColor"
            stroke-width="1.8"
            stroke-linecap="round"
          />
        </svg>
      </button>
    </div>
  </header>
</template>
