<script setup lang="ts">
import { computed, ref } from 'vue'
import { useDocDetails } from '../data/tree'
import { t } from '../i18n'
import { docs, peopleIn } from '../lib/docs'
import { fullName, people } from '../lib/family'
import { relation } from '../lib/relations'
import { parseMarks } from '../lib/text'
import { focus } from '../stores/focus'
import { answer, type Item } from '../stores/issues'
import { openDoc } from '../stores/overlays'
import type { AnswerChoice, Issue } from '../types'
import DocThumb from './DocThumb.vue'
import PersonChip from './PersonChip.vue'
import ScanCrop from './ScanCrop.vue'

/** One thing to settle. The parent gives it a new :key for each item. */
const props = defineProps<{ item: Item }>()

const first = computed(() => props.item.issues[0])
const person = computed(() => first.value.person)
const doc = computed(() => first.value.doc)
/** somebody who may be living is never searched for */
const living = computed(() => props.item.issues.some((issue) => issue.living))

const details = useDocDetails()
/** the doubtful word: where it is, and the words around it */
const reading = computed(() => {
  const { at, doc: key } = first.value
  const detail = key && details.value?.[key]
  if (!at || !detail) return null
  const [field, line, number] = at
  const plain = parseMarks(detail[field]?.[line] ?? '')
    .map((part) => part.text)
    .join('')
  const parts = plain.split('[?]')
  return {
    doubt: detail.marks?.doubts?.find((item) => item.at.join() === at.join()),
    before: parts.slice(0, number + 1).join('[?]').slice(-90),
    after: parts.slice(number + 1).join('[?]').slice(0, 60),
  }
})

const label = (issue: Issue) =>
  issue.kind === 'missing' || issue.kind === 'uncertain'
    ? t.todo.what[issue.kind][issue.what!]
    : issue.kind === 'unconfirmed'
      ? t.todo.unconfirmed
      : t.todo.alive
const notes = computed(() => [...new Set(props.item.issues.map((issue) => issue.why).filter(Boolean))])
const tried = computed(() => props.item.issues.flatMap((issue) => issue.tried ?? []))
const steps = computed(() => props.item.issues.flatMap((issue) => issue.steps ?? []))

/** what was typed, by issue */
const typed = ref<Record<string, string>>({})
const filled = computed(() => props.item.issues.filter(({ id }) => typed.value[id]?.trim()))
const busy = ref(false)
async function send(ids: string[], choice: AnswerChoice, text = '') {
  if (busy.value || !ids.length) return
  busy.value = true
  await answer(ids, choice, text)
  busy.value = false
}
async function save() {
  for (const { id } of [...filled.value]) await send([id], 'text', typed.value[id])
}
/** a reading is saved with its words: the order of the two can change before the answer is used */
const all = (choice: AnswerChoice, text = '') =>
  send(
    props.item.issues.map(({ id }) => id),
    choice,
    text,
  )
</script>

<template>
  <article class="issue">
    <!-- the sex of many people, one tap each -->
    <template v-if="item.form === 'sex'">
      <h2>{{ t.todo.sexQ }}</h2>
      <ul class="issue-sex">
        <li v-for="issue in item.issues" :key="issue.id">
          <span>{{ fullName(issue.person!) }}<small>{{ people[issue.person!].born }}</small></span>
          <button type="button" :disabled="busy" @click="send([issue.id], 'm')">{{ t.todo.man }}</button>
          <button type="button" :disabled="busy" @click="send([issue.id], 'f')">{{ t.todo.woman }}</button>
        </li>
      </ul>
    </template>

    <!-- a word that could not be read: the handwriting first, the readings after -->
    <template v-else-if="item.form === 'reading'">
      <h2>{{ t.todo.readQ }}</h2>
      <p class="issue-doc">
        <button class="textlink" type="button" @click="openDoc(doc!)">{{ docs[doc!].title }}</button>
        · {{ docs[doc!].when }}
      </p>
      <template v-if="reading">
        <ScanCrop v-if="reading.doubt?.boxes?.length" class="word" :boxes="reading.doubt.boxes" :label="t.doubt.open" />
        <div v-else class="issue-thumb"><DocThumb :doc-key="doc!" /></div>
        <blockquote>…{{ reading.before }}<mark>[?]</mark>{{ reading.after }}…</blockquote>
        <div class="issue-do">
          <button v-if="reading.doubt?.reading" type="button" @click="all('read', reading.doubt.reading)">{{ reading.doubt.reading }}</button>
          <button v-if="reading.doubt?.other" type="button" @click="all('other', reading.doubt.other)">{{ reading.doubt.other }}</button>
        </div>
      </template>
      <form class="issue-form" @submit.prevent="save">
        <input v-model="typed[first.id]" type="text" :placeholder="t.todo.readPh" :aria-label="t.todo.readPh" />
        <button type="submit" :disabled="!filled.length || busy">{{ t.todo.save }}</button>
        <button type="button" @click="all('unknown')">{{ t.todo.cannotRead }}</button>
      </form>
      <div class="issue-who"><PersonChip v-for="id in peopleIn(doc).slice(0, 6)" :key="id" :id="id" /></div>
    </template>

    <!-- something to ask the family, or a document to fetch -->
    <template v-else-if="item.form === 'question'">
      <h2>{{ first.ask }}</h2>
      <p v-if="person" class="issue-who"><PersonChip :id="person" /></p>
      <p v-if="doc && docs[doc]" class="issue-doc">
        <button class="textlink" type="button" @click="openDoc(doc)">{{ docs[doc].title }}</button>
      </p>
    </template>

    <!-- everything open about one person -->
    <template v-else>
      <h2>{{ fullName(person!) }}</h2>
      <p class="issue-doc">
        {{ [relation(person!, focus), people[person!].born, people[person!].place].filter(Boolean).join(' · ') }}
      </p>
      <p class="issue-who"><PersonChip :id="person!" /></p>
      <ul class="issue-list">
        <li v-for="issue in item.issues" :key="issue.id">
          <label :for="issue.id">{{ issue.ask ?? label(issue) }}</label>
          <em v-if="issue.value">{{ issue.value }}</em>
          <span v-if="issue.kind === 'alive'" class="issue-do">
            <button type="button" @click="send([issue.id], 'alive')">{{ t.todo.isAlive }}</button>
            <button type="button" @click="send([issue.id], 'dead')">{{ t.todo.isDead }}</button>
          </span>
          <input v-else :id="issue.id" v-model="typed[issue.id]" type="text" :placeholder="t.todo.knowPh" />
        </li>
      </ul>
    </template>

    <div v-if="notes.length || tried.length || steps.length" class="issue-more">
      <p v-for="note in notes" :key="note">{{ note }}</p>
      <template v-if="tried.length">
        <h3>{{ t.todo.tried }}</h3>
        <ul>
          <li v-for="text in tried" :key="text">{{ text }}</li>
        </ul>
      </template>
      <template v-if="steps.length">
        <h3>{{ t.todo.steps }}</h3>
        <ol>
          <li v-for="(step, i) in steps" :key="i">
            <b>{{ t.todo.do[step.do] }}:</b> {{ step.text }}
            <a v-if="step.url" :href="step.url" target="_blank" rel="noopener">{{ t.openSrc }}</a>
            <details v-if="step.mail">
              <summary>{{ t.todo.mail }}</summary>
              <pre>{{ step.mail }}</pre>
            </details>
          </li>
        </ol>
      </template>
    </div>

    <form v-if="item.form === 'person' || item.form === 'question'" class="issue-form" @submit.prevent="save">
      <textarea
        v-if="item.form === 'question'"
        v-model="typed[first.id]"
        rows="3"
        :placeholder="t.todo.knowPh"
        :aria-label="t.todo.knowPh"
      />
      <button type="submit" :disabled="!filled.length || busy">{{ t.todo.save }}</button>
      <button v-if="first.kind === 'document'" type="button" @click="all('done')">{{ t.todo.done }}</button>
      <button v-if="!living" type="button" @click="all('research')">{{ t.todo.research }}</button>
      <button type="button" @click="all('unknown')">{{ t.todo.unknown }}</button>
    </form>
  </article>
</template>
