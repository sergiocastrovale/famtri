/** The person in the centre and the Direct / Extended switch. Both live in the address, and every page follows them. */
import { computed, ref } from 'vue'
import { tree } from '../data/tree'
import { docs, peopleIn } from '../lib/docs'
import {
  ancestorsOf,
  childrenOf,
  collateralsOf,
  firstName,
  isKnown,
  kinOf,
  partnersOf,
  root,
} from '../lib/family'
import { idOf, slugOf } from '../lib/slugs'
import { router } from '../router'

const query = computed(() => router.currentRoute.value.query)
const start = isKnown(tree.focus) ? tree.focus : root

export const focus = computed(() => {
  const id = idOf(query.value.focus)
  return id && isKnown(id) ? id : start
})
export const isRoot = computed(() => focus.value === root)
export const focusName = computed(() => firstName(focus.value))
/** also closes the person card */
export const setFocus = (id: string) =>
  router.replace({
    name: router.currentRoute.value.name!,
    params: { person: '' },
    query: { ...query.value, focus: id === start ? undefined : slugOf(id) },
  })

const storageKey = 'ft-ext'
const remembered = ref(false)
try {
  remembered.value = localStorage.getItem(storageKey) === '1'
} catch {
  // storage blocked: the choice is not remembered
}
export const extended = computed(() => (query.value.ext != null ? query.value.ext === '1' : remembered.value))
export function setExtended(on: boolean) {
  remembered.value = on
  try {
    localStorage.setItem(storageKey, on ? '1' : '0')
  } catch {
    // same as above
  }
  return router.replace({ query: { ...query.value, ext: on ? '1' : undefined } })
}

const directScope = computed(
  () => new Set([...Object.keys(ancestorsOf(focus.value)), ...childrenOf(focus.value)]),
)
/** the people the pages show: ancestors and children, plus everyone's siblings and their descendants in Extended */
export const scope = computed(() =>
  extended.value
    ? new Set([
        ...directScope.value,
        ...Object.keys(collateralsOf(focus.value)),
        ...Object.keys(kinOf(focus.value)),
      ])
    : directScope.value,
)

/** the address of the tree with this person marked and their card open; siblings only have a circle in Extended */
export const treeLink = (id: string) => ({
  name: 'tree',
  params: { person: slugOf(id) },
  query: { ...query.value, ext: directScope.value.has(id) ? query.value.ext : '1' },
})

/** people who only belong to the extended view */
const extendedOnly = computed(() => {
  const partners = partnersOf(focus.value)
  const keep = new Set([...directScope.value, ...partners.flatMap((id) => Object.keys(ancestorsOf(id)))])
  const only = new Set<string>()
  for (const base of [focus.value, ...partners]) {
    for (const [id, link] of Object.entries(collateralsOf(base))) {
      const ownSibling = base === focus.value && !link.generation
      if (!keep.has(id) && !ownSibling) only.add(id)
    }
  }
  return only
})
/** in Direct, a sibling's own record stays out even when it also names the parents */
export function isDocHidden(key: string): boolean {
  if (extended.value) return false
  const about = docs[key]?.about
  const ids = about ? [about] : peopleIn(key)
  return ids.length > 0 && ids.every((id) => extendedOnly.value.has(id))
}
