/**
 * Where everything goes in the big tree: couples side by side, ancestors upwards, children at the foot.
 * In Extended, siblings are small circles on the outer side of each person.
 */
import { t } from '../i18n'
import {
  descendantsOf,
  isHalfSibling,
  isFemale,
  isKnown,
  knownChildren,
  parentsOf,
  people,
  root,
  siblingSearch,
  siblingsOf,
  treeName,
} from './family'
import { weakSource } from './grade'
import { shortRelation } from './relations'

const ROW = 330 // height of a generation
const ABOVE = 115 // a generation's section starts this far above its circles
const HALF = 100 // from the middle of a couple to each person
const GAP = 130 // between two branches
const EDGE = HALF + 86
const SIBLING = 190 // width a sibling takes
const RADIUS = 52
const SMALL = 30
const MAX_DEPTH = 16

const COLOURS = [
  '#0f8a7e', '#1c6094', '#b4552e', '#6b4ca0', '#2f7d3a',
  '#b0306a', '#8a6a12', '#3a4db0', '#a8322d', '#55702a',
] // prettier-ignore
export const generationColour = (generation: number) => COLOURS[generation % COLOURS.length]

export interface TextLine {
  text: string
  y: number
  size: number
  style: 't1' | 't2' | 't3'
}
export interface TreeNode {
  id: string
  x: number
  y: number
  radius: number
  colour: string
  small: boolean
  relation: string
  weak: 'fm' | 'wk' | null
  initial: string
  lines: TextLine[]
  /** height of the clickable area */
  height: number
}
/** the line that joins two people: parent and child, or a couple */
export interface TreeLink {
  a: string
  b: string
  path: string
}
export interface TreeLayout {
  links: TreeLink[]
  nodes: TreeNode[]
  unknowns: { x: number; y: number }[]
  couples: { x: number; y: number; colour: string }[]
  lines: { path: string; colour: string }[]
  /** "+ N more": siblings of a drawn person that have no circle of their own */
  badges: { id: string; x: number; y: number; colour: string; siblings: string[] }[]
  /** under a sibling: their descendants, who have no circle either */
  families: { id: string; x: number; y: number; colour: string; ids: string[] }[]
  /** one section per generation, from y = top down to y = bottom */
  generations: { label: string; colour: string; top: number; bottom: number }[]
  bounds: { left: number; right: number; top: number; bottom: number }
}

let pen: CanvasRenderingContext2D | null = null
/** break a text into lines that fit a width */
function wrap(text: string, size: number, width: number, max: number): string[] {
  pen ??= document.createElement('canvas').getContext('2d')!
  pen.font = `${size}px ${getComputedStyle(document.documentElement).getPropertyValue('--serif')}`
  const lines: string[] = []
  let line = ''
  for (const word of text.split(/\s+/).filter(Boolean)) {
    const longer = line ? `${line} ${word}` : word
    if (line && pen.measureText(longer).width > width) {
      lines.push(line)
      line = word
    } else line = longer
  }
  if (line) lines.push(line)
  if (lines.length > max) {
    lines.length = max
    lines[max - 1] += '…'
  }
  return lines
}

/** a couple; above = the couples each of them comes from; left/right = outer edges, row by row */
interface Unit {
  people: [string | null, string | null]
  above: [Unit | null, Unit | null]
  offset: [number, number]
  siblings: [string[], string[]]
  left: number[]
  right: number[]
}

function makeUnit(couple: (string | null)[], extended: boolean, depth = 0): Unit | null {
  const [father, mother] = couple.map((id) => (isKnown(id) ? id : null))
  if (!father && !mother) return null
  const above = (id: string | null) =>
    id && depth < MAX_DEPTH ? makeUnit(parentsOf(id), extended, depth + 1) : null
  const siblings = (id: string | null) => (id && extended ? siblingsOf(id) : [])
  const unit: Unit = {
    people: [father, mother],
    above: [above(father), above(mother)],
    offset: [-HALF, HALF],
    siblings: [siblings(father), siblings(mother)],
    left: [],
    right: [],
  }
  unit.left[0] = -EDGE - SIBLING * unit.siblings[0].length
  unit.right[0] = EDGE + SIBLING * unit.siblings[1].length
  const [f, m] = unit.above
  if (f && m) {
    // push the two branches apart until no row overlaps
    const rows = Math.min(f.right.length, m.left.length)
    let apart = 0
    for (let i = 0; i < rows; i++) apart = Math.max(apart, f.right[i] - m.left[i] + GAP)
    unit.offset = [-apart / 2, apart / 2]
  }
  unit.above.forEach((branch, side) =>
    branch?.left.forEach((_, i) => {
      unit.left[i + 1] = Math.min(unit.left[i + 1] ?? Infinity, branch.left[i] + unit.offset[side])
      unit.right[i + 1] = Math.max(unit.right[i + 1] ?? -Infinity, branch.right[i] + unit.offset[side])
    }),
  )
  return unit
}

export function layoutTree(focus: string, extended: boolean, textScale = 1): TreeLayout {
  const kids = knownChildren(focus)
  /** the bottom row: the children, or else the person and their siblings */
  const bottomRow = kids.length ? kids : [focus, ...siblingsOf(focus)]
  const top = makeUnit(parentsOf(bottomRow[0]), extended)

  const out: TreeLayout = {
    nodes: [],
    links: [],
    unknowns: [],
    couples: [],
    lines: [],
    badges: [],
    families: [],
    generations: [],
    bounds: { left: Infinity, right: -Infinity, top: 0, bottom: 235 },
  }
  const { bounds } = out
  const generationAt = (y: number) => Math.round(-y / ROW)
  const colourAt = (y: number, up = 0) => generationColour(generationAt(y) + up)
  const line = (path: string, colour: string) => out.lines.push({ path, colour })
  const widen = (x: number, room: number) => {
    bounds.left = Math.min(bounds.left, x - room)
    bounds.right = Math.max(bounds.right, x + room)
  }
  const link = (a: string | null, b: string | null, path: string) => {
    if (a && b) out.links.push({ a, b, path })
  }
  /** from a couple drawn at (x, y) down to one of their children, over the bar at height bar */
  function descent(unit: Unit, x: number, y: number, id: string, childX: number, bar: number, end: string) {
    unit.people.forEach((parent, side) => {
      if (!parent || !parentsOf(id).includes(parent)) return
      link(parent, id, `M${x + (side ? HALF : -HALF)} ${y}H${x}V${bar}H${childX}${end}`)
    })
  }
  /** which side of each person the "+ N more" badge goes */
  const badgeSide = new Map<TreeNode, number>()

  function addNode(id: string | null, x: number, y: number, outward: number, siblingOf?: string) {
    widen(x, 88)
    bounds.top = Math.min(bounds.top, y - 60)
    if (!id) {
      out.unknowns.push({ x, y })
      return
    }
    const small = !!siblingOf
    const person = people[id]
    const half = siblingOf && isHalfSibling(id, siblingOf) ? `${t.half(isFemale(id))} · ` : ''
    const relation = half + shortRelation(id, focus)
    const lines: TextLine[] = []
    let bottom = small ? 36 : 58
    const write = (texts: string[], size: number, style: TextLine['style']) => {
      for (const text of texts) {
        bottom += size * textScale * 1.18
        lines.push({ text, y: +bottom.toFixed(1), size: size * textScale, style })
      }
    }
    write(wrap(treeName(id), 22 * textScale, 170, 3), 22, 't1')
    write(wrap(relation, 15 * textScale, 175, 1), 15, 't2')
    if (extended && !small && siblingSearch(id)?.[0] === 'unsearched' && !siblingsOf(id).length) {
      write([t.sibTodo], 15, 't3')
    }
    const node: TreeNode = {
      id,
      x,
      y,
      radius: small ? SMALL : RADIUS,
      colour: colourAt(y),
      small,
      relation,
      weak: weakSource(id),
      initial: person.name[0],
      lines,
      height: Math.round(bottom + 64),
    }
    out.nodes.push(node)
    badgeSide.set(node, outward)
  }

  function addUnit(unit: Unit, x: number, y: number) {
    link(unit.people[0], unit.people[1], `M${x - HALF} ${y}H${x + HALF}`)
    out.couples.unshift({ x, y, colour: colourAt(y) })
    line(`M${x - HALF + 50} ${y}H${x + HALF - 50}`, colourAt(y))
    addNode(unit.people[0], x - HALF, y, -1)
    addNode(unit.people[1], x + HALF, y, 1)
    unit.siblings.forEach((siblings, side) => {
      if (!siblings.length) return
      const out = side ? 1 : -1
      const at = (i: number) => x + out * (HALF + SIBLING * (i + 1))
      const drops = siblings.map((_, i) => `M${at(i)} ${y - 80}V${y - 30}`).join('')
      line(`M${x + out * HALF} ${y - 52}V${y - 80}H${at(siblings.length - 1)}${drops}`, colourAt(y, 1))
      siblings.forEach((id, i) => addNode(id, at(i), y, out, unit.people[side]!))
      const person = unit.people[side]!
      const parents = unit.above[side]
      siblings.forEach((id, i) => {
        if (!parents) link(person, id, `M${x + out * HALF} ${y - 52}V${y - 80}H${at(i)}V${y - SMALL}`)
        else descent(parents, x + unit.offset[side], y - ROW, id, at(i), y - 80, `V${y - SMALL}`)
      })
    })
    unit.above.forEach((branch, side) => {
      if (!branch) return
      const from = x + unit.offset[side]
      addUnit(branch, from, y - ROW)
      const child = unit.people[side]
      if (child) descent(branch, from, y - ROW, child, x + (side ? HALF : -HALF), y - 80, `V${y - 52}`)
      line(`M${from} ${y - ROW}V${y - 80}H${x + (side ? HALF : -HALF)}V${y - 52}`, colourAt(y, 1))
    })
  }

  const count = bottomRow.length
  const spacing = count === 2 ? 380 : 220
  const at = (i: number) => (i - (count - 1) / 2) * spacing
  if (top) {
    addUnit(top, 0, -ROW)
    let path = `M0 ${-ROW}V-80M${at(0)} -80H${at(count - 1)}${bottomRow.map((_, i) => `M${at(i)} -80V-52`).join('')}`
    if (count === 1) path = `M0 ${-ROW}V-52`
    if (count === 2) path = `M0 ${-ROW}V0M${at(0) + 50} 0H${at(1) - 50}`
    line(path, generationColour(1))
    bottomRow.forEach((id, i) => {
      if (count === 2) descent(top, 0, -ROW, id, at(i) + (i ? -50 : 50), 0, '')
      else descent(top, 0, -ROW, id, at(i), count === 1 ? 0 : -80, `V-52`)
    })
  }
  bottomRow.forEach((id, i) => addNode(id, at(i), 0, i || count === 1 ? 1 : -1))

  const drawn = new Set(out.nodes.map((node) => node.id))
  for (const [node, side] of badgeSide) {
    const siblings = siblingsOf(node.id).filter((id) => !drawn.has(id))
    if (!siblings.length) continue
    const x = node.x + side * (node.radius + 50)
    widen(x, 40)
    out.badges.push({ id: node.id, x, y: node.y, colour: node.colour, siblings })
  }

  for (const node of out.nodes) {
    if (!node.small) continue
    const ids = Object.keys(descendantsOf(node.id)).filter((id) => isKnown(id) && !drawn.has(id))
    const y = node.y + node.height - 40
    if (ids.length) out.families.push({ id: node.id, x: node.x, y, colour: node.colour, ids })
  }

  const own = focus === root ? t.gens[0] : t.fSelf
  const label = (generation: number) => {
    if (!kids.length) return generation ? t.gens[generation] : own
    if (!generation) return t.fKids
    return generation === 1 ? own : t.gens[generation - 1]
  }
  for (let g = 0; g <= Math.round((-bounds.top - 60) / ROW); g++) {
    const top = -g * ROW - ABOVE
    out.generations.push({ label: label(g) ?? '', colour: generationColour(g), top, bottom: top + ROW })
  }
  return out
}
