<script setup lang="ts">
import '../styles/press.css'
import { computed } from 'vue'
import DocThumb from '../components/DocThumb.vue'
import PageSection from '../components/PageSection.vue'
import PersonChip from '../components/PersonChip.vue'
import { tree } from '../data/tree'
import { t } from '../i18n'
import { docs, peopleIn } from '../lib/docs'
import { people } from '../lib/family'
import { formatDate, yearOf } from '../lib/text'
import { focusName, isRoot, scope } from '../stores/focus'
import { openDoc } from '../stores/overlays'

const items = computed(() =>
  (tree.press ?? [])
    .map((item) => {
      const year = yearOf(item.date)
      return {
        ...item,
        year,
        day: formatDate(item.date).replace(String(year), '').trim(),
        who: [...new Set([...(item.people ?? []), ...peopleIn(item.doc)])].filter((id) => people[id]),
      }
    })
    .filter(({ who }) => (who.length ? who.some((id) => scope.value.has(id)) : isRoot.value))
    .sort((a, b) => a.date.localeCompare(b.date)),
)
</script>

<template>
  <PageSection :title="t.nav.press">
    <ol v-if="items.length" class="press">
      <li v-for="(item, i) in items" :key="i" class="pr">
        <div class="pr-d">
          <b>{{ item.year }}</b>{{ item.day }}
        </div>
        <div>
          <div class="pr-s">{{ item.source }}</div>
          <h2 v-html="item.title" />
          <p v-if="item.text" v-html="item.text" />
          <div class="pr-w"><PersonChip v-for="id in item.who" :key="id" :id="id" /></div>
          <button v-if="item.doc && docs[item.doc]" class="scb" type="button" @click="openDoc(item.doc)">
            {{ t.clip }}
          </button>
          <a v-if="item.url" class="scb" :href="item.url" target="_blank" rel="noopener">{{ t.openSrc }}</a>
        </div>
        <div v-if="item.doc && docs[item.doc]" class="pr-t"><DocThumb :doc-key="item.doc" /></div>
      </li>
    </ol>
    <p v-else class="empty">{{ t.prNone(focusName) }}</p>
  </PageSection>
</template>
