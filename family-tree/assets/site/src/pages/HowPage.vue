<script setup lang="ts">
import PageSection from '../components/PageSection.vue'
import { t } from '../i18n'
import { docs } from '../lib/docs'
import { people } from '../lib/family'
import { gradeOf } from '../lib/grade'
import type { Grade } from '../types'
import '../styles/how.css'

const grades = Object.keys(t.how.grades) as Grade[]
const count = Object.fromEntries(grades.map((grade) => [grade, 0])) as Record<Grade, number>
for (const id in people) count[gradeOf(id)]++

const stats = [
  [Object.keys(people).length - count.unk, t.how.stats.people],
  [Object.keys(docs).length, t.how.stats.docs],
  [count.proven + count.prob, t.how.stats.strong],
]
</script>

<template>
  <PageSection :title="t.nav.how">
    <div class="how">
      <p class="how-lede">{{ t.how.lede }}</p>
      <dl class="how-stats">
        <div v-for="[n, label] in stats" :key="label">
          <dt>{{ label }}</dt>
          <dd>{{ n }}</dd>
        </div>
      </dl>

      <section v-for="part in t.how.before" :key="part.h">
        <h2>{{ part.h }}</h2>
        <p v-if="part.p">{{ part.p }}</p>
        <ul v-if="part.items">
          <li v-for="item in part.items" :key="item">{{ item }}</li>
        </ul>
      </section>

      <section>
        <h2>{{ t.how.gradesH }}</h2>
        <p>{{ t.how.gradesLede }}</p>
        <ul class="how-grades">
          <li v-for="grade in grades" :key="grade">
            <span class="chip" :class="grade">{{ t.grade[grade] }}</span>
            <b>{{ count[grade] }}</b>
            <span>{{ t.how.grades[grade] }}</span>
          </li>
        </ul>
      </section>

      <section v-for="part in t.how.after" :key="part.h">
        <h2>{{ part.h }}</h2>
        <p v-if="part.p">{{ part.p }}</p>
        <ul v-if="part.items">
          <li v-for="item in part.items" :key="item">{{ item }}</li>
        </ul>
      </section>
    </div>
  </PageSection>
</template>
