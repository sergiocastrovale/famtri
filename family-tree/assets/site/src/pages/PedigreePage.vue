<script setup lang="ts">
import '../styles/pedigree.css'
import { computed, shallowRef, useTemplateRef, watch } from 'vue'
import PageSection from '../components/PageSection.vue'
import { useCompact } from '../composables/useCompact'
import { useElementSize } from '../composables/useElementSize'
import { t } from '../i18n'
import {
  ancestorsOf,
  firstName,
  isFemale,
  isKnown,
  knownParents,
  parentsOf,
  people,
  siblingsOf,
} from '../lib/family'
import { ancestorWord, relation, sideOf } from '../lib/relations'
import { yearOf } from '../lib/text'
import { extended, focus } from '../stores/focus'
import { openPerson } from '../stores/overlays'

/**
 * A few generations at a time; › walks back from any person, and the path stays on top.
 * Wide screens: four in columns. Narrow ones: three, one under the other, indented.
 */
const compact = useCompact()
const generations = computed(() => (compact.value ? 3 : 4))
const ROW = 76
const GAP = 40
const HEIGHT = ROW * 2 ** 3

interface Step {
  id: string
  generation: number
}
interface Box {
  slot: number
  id: string | null
  line: string | null
  style: Record<string, string>
  name: string
  sur?: string
  note: string
  look?: unknown[]
  /** has a › button: somebody known above */
  walks?: boolean
}
const trail = shallowRef<Step[]>([])
watch(focus, (id) => (trail.value = [{ id, generation: 0 }]), { immediate: true })
const current = computed(() => trail.value.at(-1)!)
const word = ({ id, generation }: Step) =>
  generation ? ancestorWord(generation, isFemale(id)) : relation(id, focus.value)

const scroller = useTemplateRef<HTMLElement>('scroller')
const size = useElementSize(scroller)
const width = computed(() => Math.max(190, Math.min(320, (size.value.width - 16 - 3 * GAP) / 4)))
const totalWidth = computed(() => 4 * width.value + 3 * GAP)

/** how many times each ancestor appears above the person in the centre */
const repeats = computed(() => {
  const count = new Map<string, number>()
  const go = (id: string, depth: number) => {
    if (depth > 14) return
    for (const parent of parentsOf(id)) {
      if (!parent) continue
      count.set(parent, (count.get(parent) ?? 0) + 1)
      go(parent, depth + 1)
    }
  }
  go(focus.value, 0)
  return count
})

/** slot 1 is the person; the father of slot n is 2n and the mother 2n + 1 */
const slots = computed(() => {
  const list: (string | null)[] = [null, current.value.id]
  for (let n = 1; n < 2 ** (generations.value - 1); n++) {
    const id = list[n]
    ;[list[2 * n], list[2 * n + 1]] = id ? parentsOf(id) : [null, null]
  }
  return list
})
const place = (slot: number) => {
  const column = Math.floor(Math.log2(slot))
  const inColumn = 2 ** column
  return { column, x: column * (width.value + GAP), y: ((slot - inColumn + 0.5) * HEIGHT) / inColumn }
}

const boxes = computed(() =>
  slots.value.flatMap((id, slot): Box[] => {
    if (!slot || (slot > 1 && !isKnown(slots.value[slot >> 1]))) return []
    const { column, x, y } = place(slot)
    const generation = current.value.generation + column
    const child = slot > 1 ? place(slot >> 1) : null
    const line = child && `M${child.x + width.value} ${child.y}H${child.x + width.value + GAP / 2}V${y}H${x}`
    const style = {
      left: `${x}px`,
      top: `${y - ROW / 2 + 4}px`,
      width: `${width.value}px`,
      height: `${ROW - 8}px`,
    }
    if (!isKnown(id))
      return [
        {
          slot,
          id: null,
          line,
          style,
          name: t.unknown,

          note: ancestorWord(generation, slot % 2 === 1),
        },
      ]
    const person = people[id]
    const hasMore = knownParents(id).length > 0
    const born = yearOf(person.born)
    const died = yearOf(person.died)
    const times = repeats.value.get(id) ?? 0
    const siblings = extended.value ? siblingsOf(id).length : 0
    const above = Object.keys(ancestorsOf(id)).filter(isKnown).length - 1
    const note = [
      word({ id, generation }),
      born ? `n. ${born}` : died && `† ${died}`,
      times > 1 && `↺ ${times}×`,
      column === generations.value - 1 && hasMore && t.above(above),
      siblings && t.sibN(siblings),
    ]
    return [
      {
        slot,
        id,
        line,
        style,
        name: person.name,
        sur: person.sur.replace(/\s*\(.*?\)/g, ''),
        note: note.filter(Boolean).join(' · '),
        look: [sideOf(id, focus.value), { prov: person.status === 'prov', ofoc: slot === 1 }],
        walks: hasMore && slot > 1,
      },
    ]
  }),
)

/** the slot numbers on the way down, so that sorting puts parents right after their child */
const family = (slot: number) => slot.toString(2)
const listed = computed(() =>
  compact.value ? [...boxes.value].sort((a, b) => family(a.slot).localeCompare(family(b.slot))) : boxes.value,
)
const boxStyle = (box: Box) =>
  compact.value ? { marginLeft: `${place(box.slot).column * 22}px` } : box.style

/** add everyone between the person on the left and the chosen slot to the path */
function walkTo(slot: number) {
  const steps: Step[] = []
  for (let n = slot; n > 1; n >>= 1) {
    steps.unshift({ id: slots.value[n]!, generation: current.value.generation + place(n).column })
  }
  trail.value = [...trail.value, ...steps]
}
</script>

<template>
  <PageSection :title="t.nav.open">
    <div v-if="trail.length > 1" class="ocrumb">
      <template v-for="(step, i) in trail" :key="i">
        <i v-if="i">→</i>
        <button type="button" :class="{ cur: i === trail.length - 1 }" @click="trail = trail.slice(0, i + 1)">
          {{ firstName(step.id) }}<em>{{ word(step) }}</em>
        </button>
      </template>
    </div>
    <div ref="scroller" class="oscroll">
      <div
        class="otree"
        :class="{ compact }"
        :style="compact ? undefined : { height: `${HEIGHT}px`, width: `${totalWidth}px` }"
      >
        <svg v-if="!compact">
          <template v-for="box in boxes" :key="box.slot"><path v-if="box.line" :d="box.line" /></template>
        </svg>
        <template v-for="box in listed" :key="box.slot">
          <div v-if="box.id" class="ob" :class="box.look" :style="boxStyle(box)" @click="openPerson(box.id)">
            <b>{{ box.name }}</b><span>{{ box.sur || '\u00a0' }}</span
            ><small>{{ box.note }}</small>
            <button
              v-if="box.walks"
              class="ogo"
              type="button"
              :title="t.walk"
              :aria-label="t.walk"
              @click.stop="walkTo(box.slot)"
            >
              ›
            </button>
          </div>
          <div v-else class="ob ghost" :style="boxStyle(box)">
            <b>{{ box.name }}</b><small>{{ box.note }}</small>
          </div>
        </template>
      </div>
    </div>
  </PageSection>
</template>
