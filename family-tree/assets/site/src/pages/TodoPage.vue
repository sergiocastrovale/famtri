<script setup lang="ts">
import '../styles/todo.css'
import '../styles/viewer.css'
import { computed, onActivated, ref, watch } from 'vue'
import IssueCard from '../components/IssueCard.vue'
import PageSection from '../components/PageSection.vue'
import { useIssues } from '../data/tree'
import { t } from '../i18n'
import { docs } from '../lib/docs'
import { fullName } from '../lib/family'
import { extended, setExtended } from '../stores/focus'
import { answer, answers, failed, group, issuesHere, loadAnswers } from '../stores/issues'
import type { Issue, IssueKind } from '../types'

type Tab = 'now' | 'later' | 'answered'
const tab = ref<Tab>('now')
const kind = ref<IssueKind | 'all'>('all')
const loaded = useIssues()
onActivated(loadAnswers)

const open = computed(() => issuesHere.value.filter(({ id }) => !answers.value[id]))
const lists = computed(() => ({
  now: open.value.filter((issue) => issue.now),
  later: open.value.filter((issue) => !issue.now),
}))
const answered = computed(() =>
  Object.entries(answers.value).sort(([, a], [, b]) => b.date.localeCompare(a.date)),
)
const list = computed(() => (tab.value === 'answered' ? [] : lists.value[tab.value]))
const kinds = computed(() => [...new Set(list.value.map((issue) => issue.kind))])
const items = computed(() =>
  group(list.value.filter((issue) => kind.value === 'all' || issue.kind === kind.value)),
)
const counts = computed(() => ({
  now: group(lists.value.now).length,
  later: group(lists.value.later).length,
  answered: answered.value.length,
}))

/** answering takes the item away, so the next one comes to the same place */
const place = ref(0)
const at = computed(() => Math.min(place.value, items.value.length - 1))
const step = (by: number) => (place.value = (at.value + by + items.value.length) % items.value.length)
watch([tab, kind], () => (place.value = 0))
watch(tab, () => (kind.value = 'all'))

const byId = computed(() => new Map((loaded.value ?? []).map((issue) => [issue.id, issue])))
function title(id: string) {
  const issue: Issue | undefined = byId.value.get(id)
  if (!issue) return id
  if (issue.ask) return issue.ask
  const about = issue.person ? fullName(issue.person) : docs[issue.doc!]?.title
  return `${t.todo.kinds[issue.kind]} · ${about}`
}
</script>

<template>
  <PageSection :title="t.nav.todo">
    <template #beside>
      <span v-if="items.length" class="count">{{ at + 1 }} / {{ items.length }}</span>
    </template>
    <p v-if="failed" class="todo-failed" role="alert">{{ t.todo.failed }}</p>
    <div class="segs">
      <button
        v-for="name in ['now', 'later', 'answered'] as const"
        :key="name"
        type="button"
        :class="{ on: tab === name }"
        @click="tab = name"
      >
        {{ t.todo.tabs[name] }} {{ counts[name] }}
      </button>
    </div>
    <div v-if="kinds.length > 1" class="segs todo-kinds">
      <button
        v-for="name in ['all', ...kinds] as const"
        :key="name"
        type="button"
        :class="{ on: kind === name }"
        @click="kind = name"
      >
        {{ name === 'all' ? t.todo.all : t.todo.kinds[name] }}
      </button>
    </div>

    <ol v-if="tab === 'answered' && answered.length" class="todo-done">
      <li v-for="[id, given] in answered" :key="id">
        <div>
          <b>{{ title(id) }}</b>
          <p>{{ t.todo.choices[given.choice] }}{{ given.text ? `: ${given.text}` : '' }}</p>
          <small>{{ given.applied ? t.todo.applied(given.applied.note) : t.todo.waiting }}</small>
        </div>
        <button v-if="!given.applied && byId.has(id)" class="scb" type="button" @click="answer([id], null)">
          {{ t.todo.change }}
        </button>
      </li>
    </ol>
    <template v-else-if="items.length">
      <IssueCard :key="items[at].key" :item="items[at]" />
      <nav v-if="items.length > 1" class="todo-nav">
        <button class="scb" type="button" @click="step(-1)">‹ {{ t.previous }}</button>
        <button class="scb" type="button" @click="step(1)">{{ t.todo.skip }} ›</button>
      </nav>
    </template>
    <p v-else-if="loaded" class="empty">{{ t.todo.none }}</p>
    <p v-if="!extended && tab !== 'answered'" class="todo-note">
      {{ t.todo.siblings }}
      <button class="scb" type="button" @click="setExtended(true)">{{ t.ext[1] }}</button>
    </p>
  </PageSection>
</template>
