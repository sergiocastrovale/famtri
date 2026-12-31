<script setup lang="ts">
import '../styles/list.css'
import { computed, ref } from 'vue'
import PageSection from '../components/PageSection.vue'
import { useCompact } from '../composables/useCompact'
import { t } from '../i18n'
import { ancestorsOf, collateralsOf, fullName, isKnown, kinOf, people } from '../lib/family'
import { firstYear } from '../lib/places'
import { shortRelation, sideName, sideOf } from '../lib/relations'
import { plain, yearOf } from '../lib/text'
import { extended, focus } from '../stores/focus'
import { openPerson } from '../stores/overlays'

const columns = [
  ['name', t.c_name],
  ['generation', t.c_gen],
  ['side', t.c_side],
  ['born', t.born],
  ['died', t.died],
  ['first', t.c_yr],
  ['records', t.c_nd],
] as const
type Column = (typeof columns)[number][0]

/** below 1200px these share a cell; the heading sorts by the first */
const MERGED: { label: string; keys: Column[] }[] = [
  { label: t.c_name, keys: ['name', 'generation', 'side'] },
  { label: t.c_life, keys: ['born', 'died'] },
  { label: t.c_yr, keys: ['first', 'records'] },
]
const labels = Object.fromEntries(columns) as Record<Column, string>
const compact = useCompact()
const groups = computed(() =>
  compact.value ? MERGED : columns.map(([key, label]) => ({ label, keys: [key] as Column[] })),
)

/** "c. 1850" stays approximate; "175?" stays as written */
function showYear(text = ''): string {
  const year = yearOf(text)
  if (year) return /^c\./i.test(text) ? `c. ${year}` : String(year)
  return text.match(/\b\d{3}\?/)?.[0] ?? '—'
}

const rows = computed(() => {
  // siblings sort right after the ancestors of their generation
  const generations: Record<string, number> = { ...ancestorsOf(focus.value) }
  const siblings = extended.value ? collateralsOf(focus.value) : {}
  for (const [id, { generation }] of Object.entries(siblings)) generations[id] ??= generation + 0.5
  const kin = extended.value ? kinOf(focus.value) : {}
  for (const [id, { generation, down }] of Object.entries(kin))
    generations[id] ??= generation + 0.5 + down / 10
  return Object.keys(generations)
    .filter((id) => id !== focus.value && isKnown(id))
    .map((id) => {
      const { born, died, place = '', role = '', docs = [] } = people[id]
      const generation = generations[id]
      return {
        id,
        name: fullName(id),
        generation,
        generationName:
          siblings[id] || kin[id] ? shortRelation(id, focus.value) : (t.gens[generation] ?? generation),
        side: sideOf(id, focus.value),
        born: yearOf(born),
        bornText: showYear(born),
        died: yearOf(died),
        diedText: showYear(died),
        first: firstYear(id),
        records: docs.length,
        words: plain(`${fullName(id)} ${place} ${role}`),
      }
    })
})

const query = ref('')
const sortBy = ref<Column>('generation')
const direction = ref(1)
function sort(column: Column) {
  direction.value = sortBy.value === column ? -direction.value : 1
  sortBy.value = column
}
const shown = computed(() => {
  const wanted = plain(query.value.trim())
  const column = sortBy.value
  const compare = (x: string | number, y: string | number) =>
    typeof x === 'string' && typeof y === 'string' ? x.localeCompare(y) : +x - +y
  return rows.value
    .filter((row) => row.words.includes(wanted))
    .sort((a, b) => {
      const [x, y] = [a[column], b[column]]
      // unknown values stay at the end, whatever the direction
      if (x === null || y === null) return +(x === null) - +(y === null)
      return compare(x, y) * direction.value
    })
})
const ariaSort = (keys: Column[]) =>
  keys.includes(sortBy.value) ? (direction.value > 0 ? 'ascending' : 'descending') : undefined

function text(row: (typeof rows.value)[number], column: Column): string | number {
  if (column === 'name') return row.name
  if (column === 'generation') return row.generationName
  if (column === 'side') return row.side ? sideName(row.side) : '—'
  if (column === 'born') return row.bornText
  if (column === 'died') return row.diedText
  if (column === 'first') return row.first ?? '—'
  return row.records
}
/** a merged cell's small lines; unknowns are left out */
const under = (row: (typeof rows.value)[number], [, ...rest]: Column[]) =>
  rest.filter((column) => text(row, column) !== '—')
</script>

<template>
  <PageSection class="plist" :title="t.nav.list">
    <input v-model="query" type="search" :placeholder="t.lsPh" :aria-label="t.lsPh" />
    <div class="plist-scroll">
      <table>
        <thead>
          <tr>
            <th v-for="{ label, keys } in groups" :key="keys[0]" :aria-sort="ariaSort(keys)">
              <button type="button" :class="{ on: keys.includes(sortBy) }" @click="sort(keys[0]!)">
                {{ label }}
              </button>
            </th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="row in shown" :key="row.id" @click="openPerson(row.id)">
            <td v-for="{ keys } in groups" :key="keys[0]">
              <span v-if="compact && keys[0] === 'born' && row.bornText !== '—'" class="born" :title="t.born">
                <i>★</i> {{ row.bornText }}
              </span>
              <template v-else>{{ text(row, keys[0]!) }}</template>
              <template v-if="keys[0] === 'name'">
                <small v-if="keys.length > 1">{{
                  under(row, keys)
                    .map((column) => text(row, column))
                    .join(' · ')
                }}</small>
              </template>
              <small v-else v-for="column in under(row, keys)" :key="column" :title="labels[column]">
                <template v-if="column === 'died'">† </template>
                <svg v-else viewBox="0 0 12 14" width="10" height="12" aria-hidden="true">
                  <path d="M1.5 1h6l3 3v9h-9zM7.5 1v3h3M4 7h4M4 9.5h4" />
                </svg>
                {{ text(row, column) }}
              </small>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </PageSection>
</template>
