import { onBeforeUnmount, onMounted, shallowRef, type Ref } from 'vue'

/** Size of an element, kept up to date. While the element is hidden it keeps the last real size. */
export function useElementSize(element: Readonly<Ref<HTMLElement | SVGElement | null>>) {
  const size = shallowRef({ width: 0, height: 0 })
  const observer = new ResizeObserver(([entry]) => {
    const { width, height } = entry.contentRect
    if (width) size.value = { width, height }
  })
  onMounted(() => element.value && observer.observe(element.value))
  onBeforeUnmount(() => observer.disconnect())
  return size
}
