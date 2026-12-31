<script setup lang="ts">
import '../styles/tree.css'
import { computed, shallowRef, useTemplateRef, watch } from 'vue'
import { useRoute } from 'vue-router'
import TreeCircle from '../components/TreeCircle.vue'
import TreeRail from '../components/TreeRail.vue'
import { useElementSize } from '../composables/useElementSize'
import { usePanZoom } from '../composables/usePanZoom'
import { useTrace } from '../composables/useTrace'
import { t } from '../i18n'
import { ancestorsOf, collateralsOf, fullName, treeName } from '../lib/family'
import { layoutTree } from '../lib/treeLayout'
import { extended, focus } from '../stores/focus'
import { card, openMore, openPerson } from '../stores/overlays'

/** width of the generations bar, as in tree.css */
const RAIL = 34
/** on a phone the tree opens closer, so the names can be read */
const PHONE = 760
const PHONE_SCALE = 0.75
const PHONE_TEXT = 1.15
/** going to a generation zooms in at least this far */
const READABLE = 0.5
/** width of the person card, as in card.css, and the least room beside it worth using */
const CARD = 600
const BESIDE = 170
/** people further apart than this belong to different branches */
const BRANCH_GAP = 260

const svg = useTemplateRef<SVGSVGElement>('svg')
const stage = useTemplateRef<HTMLElement>('stage')
const size = useElementSize(stage)
const layout = computed(() =>
  layoutTree(focus.value, extended.value, size.value.width && size.value.width <= PHONE ? PHONE_TEXT : 1),
)
const { tracing, picking, picks, path, toggle, pick } = useTrace(
  layout,
  computed(() => `${focus.value} ${extended.value}`),
)
/** the person clicked is already in view: the tree stays still */
let clicked: string | null = null
function open(id: string) {
  if (picking.value) return pick(id)
  clicked = id
  openPerson(id)
}
/** the two ends, as they are chosen */
const ends = computed(() => picks.value.map(treeName).join(' → '))
const panZoom = usePanZoom(svg)
const { expanded, start, toggleWhole, zoom, centreOn, goTo } = panZoom

/** bring a generation to the middle of the screen */
function goToGeneration({ top, bottom }: { top: number; bottom: number }) {
  const row = [...layout.value.nodes, ...layout.value.unknowns].filter(
    (node) => node.y >= top && node.y < bottom,
  )
  if (!row.length) return
  // the row can also hold the partner's family: go to the centre person's own, where it is there
  const ancestors = ancestorsOf(focus.value)
  const siblings = collateralsOf(focus.value)
  const own = row.filter(
    (node) => 'id' in node && ((node.id as string) in ancestors || (node.id as string) in siblings),
  )
  const xs = (own.length ? own : row).map((node) => node.x).sort((a, b) => a - b)
  /** branches: people standing together */
  const groups: number[][] = []
  for (const next of xs) {
    const last = groups.at(-1)
    if (last && next - last[last.length - 1] <= BRANCH_GAP) last.push(next)
    else groups.push([next])
  }
  const centre = (list: number[]) => (list[0] + list[list.length - 1]) / 2
  // everyone if they sit comfortably on screen, else the branch closest to where we are
  const x = (visible: number, current: number) =>
    xs[xs.length - 1] - xs[0] <= visible * 0.6
      ? centre(xs)
      : centre(
          groups.reduce((best, next) =>
            Math.abs(centre(next) - current) < Math.abs(centre(best) - current) ? next : best,
          ),
        )
  // circles sit on the row's line, names hang below it
  goTo(x, row[0].y + 40, RAIL, size.value.width <= PHONE ? PHONE_SCALE : READABLE)
}

const route = useRoute()
const cardPerson = computed(() =>
  route.name === 'tree' && card.value?.kind === 'person' ? card.value.id : null,
)
/** stays marked after the card closes */
const marked = shallowRef<string | null>(null)

/** a card opened from a link or the search: bring that person into view, beside the card if there is room */
function reveal() {
  const id = cardPerson.value
  const { width } = size.value
  if (!id || id === clicked || !width) return
  const { nodes, badges, families } = layout.value
  // someone without a circle is counted in a badge
  const spot =
    nodes.find((node) => node.id === id) ??
    badges.find((badge) => badge.siblings.includes(id)) ??
    families.find((family) => family.ids.includes(id))
  if (!spot) return
  const room = (width - CARD) / 2 - RAIL
  const shift = room < BESIDE ? 0 : (width - RAIL - room) / 2
  goTo(
    (visible) => {
      const aside = (shift * visible) / (width - RAIL)
      // left of the card, or right of it at the right edge of the tree
      return spot.x + (spot.x + aside > layout.value.bounds.right ? -aside : aside)
    },
    spot.y,
    RAIL,
    width <= PHONE ? PHONE_SCALE : READABLE,
  )
}
watch(
  cardPerson,
  (id) => {
    if (id) marked.value = id
    reveal()
    if (!id) clicked = null
  },
  { immediate: true, flush: 'post' },
)

/** open near the person in the centre, at a readable size; "reset" shows the whole tree */
watch(
  [layout, size],
  () => {
    const { width, height } = size.value
    if (!width) return
    const { left, right, top, bottom } = layout.value.bounds
    const header = 68
    const fit = Math.min((width - RAIL) / (right - left + 60), (height - header) / (bottom - top + 30))
    const scale = Math.min(1, Math.max(fit, width <= PHONE ? PHONE_SCALE : Math.min(0.62, height / 900)))
    const wholeTop = (top + bottom) / 2 - (height + header) / 2 / fit
    start(
      [(left + right) / 2 - (width + RAIL) / fit / 2, wholeTop, width / fit, height / fit],
      [
        -(width + RAIL) / scale / 2,
        scale === fit ? wholeTop : bottom + 30 - height / scale,
        width / scale,
        height / scale,
      ],
    )
    reveal()
  },
  { flush: 'post' },
)

/** moving through the tree with the keyboard brings each circle into view */
function onFocus(event: FocusEvent, x: number, y: number) {
  if ((event.target as Element).matches(':focus-visible')) centreOn(x, y)
}
</script>

<template>
  <section class="view tree-page">
    <div ref="stage" class="treestage">
      <svg ref="svg" class="tree" :class="{ picking, traced: path }" role="group" :aria-label="t.nav.tree">
        <defs>
          <pattern
            id="famht"
            width="11"
            height="16"
            patternUnits="userSpaceOnUse"
            patternTransform="rotate(45)"
          >
            <rect width="3" height="11" fill="#fff" opacity=".3" />
          </pattern>
        </defs>
        <rect
          v-for="couple in layout.couples"
          :key="`${couple.x} ${couple.y}`"
          class="cp"
          :style="{ '--c': couple.colour }"
          :x="couple.x - 166"
          :y="couple.y - 66"
          width="332"
          height="132"
          rx="66"
        />
        <path
          v-for="line in layout.lines"
          :key="line.path"
          class="ln"
          :style="{ '--c': line.colour }"
          :d="line.path"
        />
        <path v-for="(link, i) in path?.lines" :key="i" class="lit" :d="link.path" />
        <g
          v-for="{ x, y } in layout.unknowns"
          :key="`${x} ${y}`"
          class="unk"
          :transform="`translate(${x} ${y})`"
        >
          <circle class="ov" r="52" />
          <text y="16" font-size="46">?</text>
          <text y="80" font-size="15">{{ t.unknown }}</text>
        </g>
        <TreeCircle
          v-for="node in layout.nodes"
          :key="`${node.id} ${node.x} ${node.y}`"
          :node="node"
          :class="{ on: path?.ids.has(node.id), end: picks.includes(node.id), mark: node.id === marked }"
          @open="open(node.id)"
          @focusin="onFocus($event, node.x, node.y)"
        />
        <g
          v-for="badge in layout.badges"
          :key="`${badge.id} ${badge.x} ${badge.y}`"
          class="mb"
          :style="{ '--c': badge.colour }"
          :transform="`translate(${badge.x} ${badge.y})`"
          tabindex="0"
          role="button"
          aria-haspopup="dialog"
          :aria-label="t.moreH(badge.siblings.length, fullName(badge.id))"
          @click="!picking && openMore(badge.id, badge.siblings)"
          @keydown.enter.space.prevent="!picking && openMore(badge.id, badge.siblings)"
          @focusin="onFocus($event, badge.x, badge.y)"
        >
          <rect x="-37" y="-14" width="74" height="28" rx="14" />
          <text y="5.5">{{ t.tr_more(badge.siblings.length) }}</text>
        </g>
        <g
          v-for="family in layout.families"
          :key="`${family.id} ${family.x}`"
          class="mb"
          :style="{ '--c': family.colour }"
          :transform="`translate(${family.x} ${family.y})`"
          tabindex="0"
          role="button"
          aria-haspopup="dialog"
          :aria-label="t.descH(family.ids.length, fullName(family.id))"
          @click="!picking && openMore(family.id, family.ids, 'family')"
          @keydown.enter.space.prevent="!picking && openMore(family.id, family.ids, 'family')"
          @focusin="onFocus($event, family.x, family.y)"
        >
          <rect x="-62" y="-14" width="124" height="28" rx="14" />
          <text y="5.5">{{ t.descN(family.ids.length) }}</text>
        </g>
      </svg>
      <TreeRail
        :generations="layout.generations"
        :box="panZoom.box"
        :width="size.width"
        :height="size.height"
        @go="goToGeneration"
      />
      <p v-if="picks.length" class="fb trace-ends" role="status">{{ ends }}</p>
      <div class="fb zoomb">
        <button class="trace" type="button" :aria-pressed="tracing" @click="toggle">{{ t.tr_focus }}</button>
        <button type="button" :aria-label="t.zoomOut" @click="zoom(1 / 1.6)">−</button>
        <button type="button" :aria-label="t.zoomIn" @click="zoom(1.6)">+</button>
        <button
          type="button"
          :title="expanded ? t.tr_back : t.tr_fit"
          :aria-label="expanded ? t.tr_back : t.tr_fit"
          :aria-pressed="expanded"
          @click="toggleWhole"
        >
          <svg viewBox="0 0 20 20" width="14" height="14" aria-hidden="true">
            <path
              :d="
                expanded ? 'M3 8h5V3M17 8h-5V3M3 12h5v5M17 12h-5v5' : 'M8 3H3v5M12 3h5v5M8 17H3v-5M12 17h5v-5'
              "
              fill="none"
              stroke="currentColor"
              stroke-width="1.8"
              stroke-linecap="round"
              stroke-linejoin="round"
            />
          </svg>
        </button>
      </div>
    </div>
  </section>
</template>
