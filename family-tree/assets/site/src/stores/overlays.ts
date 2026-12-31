/** What is open on top of the page: person card, document, person picker, search. */
import { computed, ref, shallowRef } from 'vue'
import { docKeys } from '../lib/docs'
import { idOf, slugOf } from '../lib/slugs'
import { router } from '../router'

/** "more" lists the siblings the tree has no circle for; "family" a sibling's descendants */
export type Card = { kind: 'person'; id: string } | { kind: 'more' | 'family'; id: string; ids: string[] }

/** the person card lives in the address, so it can be shared; the sibling lists do not */
const list = shallowRef<Card | null>(null)
export const card = computed<Card | null>(() => {
  const id = idOf(router.currentRoute.value.params.person)
  return id ? { kind: 'person', id } : list.value
})
export const openDocKey = ref<string | null>(null)
export const pickerOpen = ref(false)
export const searchOpen = ref(false)

/** the current page with this person's card on it, or with none */
const at = (person: string) => {
  const { name, query } = router.currentRoute.value
  return { name: name!, params: { person }, query }
}

export function openPerson(id: string) {
  openDocKey.value = null
  list.value = null
  router.push(at(slugOf(id)))
}
export function openMore(id: string, ids: string[], kind: 'more' | 'family' = 'more') {
  list.value = { kind, id, ids }
  if (router.currentRoute.value.params.person) router.replace(at(''))
}
export function closeCard() {
  list.value = null
  if (!router.currentRoute.value.params.person) return
  const target = router.resolve(at(''))
  // undo the step that opened the card, when there is one
  if (router.options.history.state.back === target.fullPath) router.back()
  else router.replace(target)
}
export const openDoc = (key: string) => (openDocKey.value = key)
export const closeDoc = () => (openDocKey.value = null)

/** everything but the card in the address, which the next navigation drops */
export function closeAll() {
  list.value = null
  openDocKey.value = null
  pickerOpen.value = false
  searchOpen.value = false
}
/** Escape closes the one on top */
export function closeTop() {
  if (searchOpen.value) searchOpen.value = false
  else if (openDocKey.value) closeDoc()
  else if (pickerOpen.value) pickerOpen.value = false
  else closeCard()
}

/** the documents the viewer steps through: the wall's current filter, or all */
export const wallKeys = shallowRef<string[]>(docKeys)
export const viewerKeys = computed(() =>
  openDocKey.value && wallKeys.value.includes(openDocKey.value) ? wallKeys.value : docKeys,
)
