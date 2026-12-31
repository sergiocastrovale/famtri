import { onBeforeUnmount, shallowRef } from 'vue'

/** true below 1200px, where the pages switch to their narrow layout */
export function useCompact() {
  const query = matchMedia('(max-width: 1199px)')
  const compact = shallowRef(query.matches)
  const update = () => (compact.value = query.matches)
  query.addEventListener('change', update)
  onBeforeUnmount(() => query.removeEventListener('change', update))
  return compact
}
