import { computed, onActivated, onDeactivated, ref, shallowRef, watch, type Ref } from 'vue'
import type { TreeLayout, TreeLink } from '../lib/treeLayout'
import { card, openDocKey, searchOpen } from '../stores/overlays'

/** steps from one person to everyone the drawn lines reach */
function distances(links: TreeLink[], from: string): Map<string, number> {
  const next = new Map<string, string[]>()
  const add = (a: string, b: string) => next.set(a, [...(next.get(a) ?? []), b])
  for (const { a, b } of links) {
    add(a, b)
    add(b, a)
  }
  const found = new Map([[from, 0]])
  for (const [id, steps] of found) {
    for (const other of next.get(id) ?? []) if (!found.has(other)) found.set(other, steps + 1)
  }
  return found
}

/**
 * Focus mode: choose two people in the tree and keep only what joins them lit.
 * Every shortest way counts, so two siblings are joined through both parents.
 */
export function useTrace(layout: Ref<TreeLayout>, subject: Ref<unknown>) {
  const tracing = ref(false)
  const picks = shallowRef<string[]>([])
  const clear = () => (picks.value = [])
  watch(subject, clear)

  function toggle() {
    tracing.value = !tracing.value
    clear()
  }
  /** still choosing: a click picks a person; once both are chosen it opens their card as usual */
  const picking = computed(() => tracing.value && picks.value.length < 2)
  /** first the start, then the end */
  function pick(id: string) {
    const [from] = picks.value
    if (from === id) clear()
    else picks.value = from ? [from, id] : [id]
  }

  const path = computed(() => {
    const [from, to] = picks.value
    if (!from || !to) return null
    const { links } = layout.value
    const near = distances(links, from)
    const far = distances(links, to)
    const total = near.get(to)
    if (total === undefined) return null
    const on = (a: string, b: string) => (near.get(a) ?? Infinity) + 1 + (far.get(b) ?? Infinity) === total
    const lit = links.filter(({ a, b }) => on(a, b) || on(b, a))
    return { ids: new Set([from, to, ...lit.flatMap(({ a, b }) => [a, b])]), lines: lit }
  })

  /** Escape leaves the mode, unless something on top is what it closes */
  function onKey(event: KeyboardEvent) {
    if (event.key === 'Escape' && tracing.value && !searchOpen.value && !card.value && !openDocKey.value)
      toggle()
  }
  onActivated(() => addEventListener('keydown', onKey, true))
  onDeactivated(() => removeEventListener('keydown', onKey, true))

  return { tracing, picking, picks, path, toggle, pick }
}
