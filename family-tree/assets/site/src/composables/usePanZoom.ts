import { onBeforeUnmount, onMounted, shallowRef, type Ref } from 'vue'

export type ViewBox = [x: number, y: number, width: number, height: number]

const CLICK_SLOP = 5
const GLIDE_MS = 350

/**
 * Drag, wheel, pinch and double-click on an svg. The viewBox is written straight to the element,
 * so moving around never re-renders the page.
 */
export function usePanZoom(svg: Readonly<Ref<SVGSVGElement | null>>) {
  /** the box that shows everything; limits how far one can go */
  let whole: ViewBox = [0, 0, 1, 1]
  let view: ViewBox = whole
  /** the current viewBox, for what has to follow it from outside the svg */
  const box = shallowRef<ViewBox>(whole)

  /** showing everything after the button: pressing it again goes back */
  const expanded = shallowRef(false)
  let before: ViewBox = whole
  let frameRequest = 0

  function apply([x, y, width, height]: ViewBox) {
    const keep = (value: number, start: number, length: number, size: number) =>
      Math.max(start - size / 2, Math.min(start + length - size / 2, value))
    view = [keep(x, whole[0], whole[2], width), keep(y, whole[1], whole[3], height), width, height]
    box.value = view
    svg.value?.setAttribute('viewBox', view.map((n) => n.toFixed(1)).join(' '))
  }
  /** stop where we are: somebody else is moving the view */
  function take() {
    cancelAnimationFrame(frameRequest)
    expanded.value = false
  }
  function set(next: ViewBox) {
    take()
    apply(next)
  }
  /** move there smoothly */
  function glide(to: ViewBox) {
    take()
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) return apply(to)
    const from = view
    const began = performance.now()
    const step = (now: number) => {
      const done = Math.min(1, Math.max(0, (now - began) / GLIDE_MS))
      const eased = 1 - (1 - done) ** 3
      apply(from.map((value, i) => value + (to[i] - value) * eased) as ViewBox)
      if (done < 1) frameRequest = requestAnimationFrame(step)
    }
    frameRequest = requestAnimationFrame(step)
  }

  function start(all: ViewBox, first: ViewBox) {
    whole = all
    set(first)
  }
  function toggleWhole() {
    if (expanded.value) return glide(before)
    const here = view
    glide(whole)
    before = here
    expanded.value = true
  }
  /** bring a part into view, as large as it fits */
  function show([x, y, width, height]: ViewBox) {
    const { clientWidth, clientHeight } = svg.value ?? {}
    if (!clientWidth || !clientHeight) return
    const ratio = clientWidth / clientHeight
    const [wide, tall] = [Math.max(width, height * ratio), Math.max(height, width / ratio)]
    glide([x - (wide - width) / 2, y - (tall - height) / 2, wide, tall])
  }
  const centreOn = (x: number, y: number) => set([x - view[2] / 2, y - view[3] / 2, view[2], view[3]])
  /**
   * Bring a point to the middle of what is right of a bar `inset` pixels wide,
   * zooming in first if the drawing is smaller than `minScale`.
   */
  function goTo(
    x: (visibleWidth: number, currentX: number) => number,
    y: number,
    inset: number,
    minScale: number,
  ) {
    const { scale } = frame()
    const next = Math.max(scale, minScale)
    const [width, height] = [(view[2] * scale) / next, (view[3] * scale) / next]
    const middle = x(width - inset / next, view[0] + view[2] / 2)
    glide([middle - inset / next / 2 - width / 2, y - height / 2, width, height])
  }

  /** cx, cy: the point that stays still, from 0 to 1 */
  function zoom(factor: number, cx = 0.5, cy = 0.5) {
    const width = Math.min(whole[2] * 1.5, Math.max(Math.min(whole[2] / 16, 500), view[2] / factor))
    const height = (view[3] * width) / view[2]
    set([view[0] + (view[2] - width) * cx, view[1] + (view[3] - height) * cy, width, height])
  }

  /** screen pixels per unit, and where the drawing sits on screen */
  function frame() {
    const box = svg.value!.getBoundingClientRect()
    const scale = Math.min(box.width / view[2], box.height / view[3])
    const [width, height] = [view[2] * scale, view[3] * scale]
    return {
      scale,
      width,
      height,
      left: box.left + (box.width - width) / 2,
      top: box.top + (box.height - height) / 2,
    }
  }
  function zoomAt(factor: number, clientX: number, clientY: number) {
    const { left, top, width, height } = frame()
    zoom(factor, (clientX - left) / width, (clientY - top) / height)
  }

  const pointers = new Map<number, [number, number]>()
  let last: [number, number] = [0, 0]
  let pinch = 0
  let moved = 0
  const spread = () => {
    const [a, b] = [...pointers.values()]
    return { size: Math.hypot(a[0] - b[0], a[1] - b[1]), x: (a[0] + b[0]) / 2, y: (a[1] + b[1]) / 2 }
  }

  function onWheel(event: WheelEvent) {
    event.preventDefault()
    if (event.ctrlKey || event.metaKey) {
      zoomAt(Math.exp(-event.deltaY * (event.ctrlKey ? 0.01 : 0.0025)), event.clientX, event.clientY)
      return
    }
    const step = (event.deltaMode ? 16 : 1) / frame().scale
    const sideways = event.shiftKey && !event.deltaX
    const [dx, dy] = sideways ? [event.deltaY, 0] : [event.deltaX, event.deltaY]
    set([view[0] + dx * step, view[1] + dy * step, view[2], view[3]])
  }
  function onDown(event: PointerEvent) {
    cancelAnimationFrame(frameRequest)
    last = [event.clientX, event.clientY]
    pointers.set(event.pointerId, last)
    moved = 0
    if (pointers.size === 2) pinch = spread().size
  }
  function onMove(event: PointerEvent) {
    if (!pointers.has(event.pointerId)) return
    pointers.set(event.pointerId, [event.clientX, event.clientY])
    if (pointers.size === 2 && pinch) {
      const { size, x, y } = spread()
      zoomAt(size / pinch, x, y)
      pinch = size
      moved = 99
      return
    }
    const [dx, dy] = [event.clientX - last[0], event.clientY - last[1]]
    moved += Math.abs(dx) + Math.abs(dy)
    if (moved < CLICK_SLOP) return
    svg.value!.classList.add('drag')
    svg.value!.setPointerCapture(event.pointerId)
    const { scale } = frame()
    set([view[0] - dx / scale, view[1] - dy / scale, view[2], view[3]])
    last = [event.clientX, event.clientY]
  }
  function onUp(event: PointerEvent) {
    pointers.delete(event.pointerId)
    if (pointers.size < 2) pinch = 0
    if (!pointers.size) svg.value!.classList.remove('drag')
  }
  /** the click that ends a drag opens nothing */
  function onClick(event: MouseEvent) {
    if (moved < CLICK_SLOP) return
    event.stopImmediatePropagation()
    event.preventDefault()
    moved = 0
  }

  const listeners = new AbortController()
  onMounted(() => {
    const element = svg.value
    if (!element) return // no image to move
    const { signal } = listeners
    element.addEventListener('wheel', onWheel, { passive: false, signal })
    element.addEventListener('dblclick', (event) => zoomAt(2, event.clientX, event.clientY), { signal })
    element.addEventListener('pointerdown', onDown, { signal })
    element.addEventListener('pointermove', onMove, { signal })
    element.addEventListener('pointerup', onUp, { signal })
    element.addEventListener('pointercancel', onUp, { signal })
    element.addEventListener('click', onClick, { capture: true, signal })
  })
  onBeforeUnmount(() => {
    cancelAnimationFrame(frameRequest)
    listeners.abort()
  })

  return { box, expanded, start, toggleWhole, zoom, show, centreOn, goTo }
}
