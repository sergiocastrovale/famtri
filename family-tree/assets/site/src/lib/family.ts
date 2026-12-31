/** Who is related to whom. Everything here comes from the data and never changes. */
import { tree } from '../data/tree'
import { yearOf } from './text'

export const people = tree.people
export const root = tree.root
const parents = tree.parents ?? {}

export const isKnown = (id?: string | null): id is string =>
  !!id && !!people[id]?.name && people[id].status !== 'unk'
export const fullName = (id: string) => [people[id]?.name || '?', people[id]?.sur].filter(Boolean).join(' ')
export const firstName = (id: string) => people[id]?.nick || people[id]?.name.split(' ')[0] || '?'
export const lastSurname = (id: string) =>
  (people[id].sur || '')
    .replace(/\(.*?\)/g, '')
    .split(' ')
    .filter((word) => word.length > 2)
    .at(-1) ?? ''
export const shortName = (id: string) => `${firstName(id)} ${lastSurname(id)}`.trim()
/** first, second and last name: enough to tell namesakes apart in the tree */
export function treeName(id: string) {
  const person = people[id]
  const words = `${person?.nick || person?.name || '?'} ${person?.sur ?? ''}`
    .replace(/\(.*?\)/g, '')
    .split(' ')
    .filter((word) => word && !/^(de|do|da|dos|das|e)$/i.test(word))
  return (words.length > 3 ? [words[0], words[1], words.at(-1)] : words).join(' ')
}
export const birthYear = (id: string) => yearOf(people[id]?.born)
export const byBirth = (a: string, b: string) => (birthYear(a) ?? 9999) - (birthYear(b) ?? 9999)

export const parentsOf = (id: string) => parents[id] ?? [null, null]
export const knownParents = (id: string) => parentsOf(id).filter(isKnown)

const mothers = new Set(Object.values(parents).map((pair) => pair?.[1]))
export const isFemale = (id: string) => (people[id]?.sex ? people[id].sex === 'f' : mothers.has(id))

function link(map: Map<string, Set<string>>, from: string, to: string) {
  if (!map.has(from)) map.set(from, new Set())
  map.get(from)!.add(to)
}

const childMap = new Map<string, Set<string>>()
const partnerMap = new Map<string, Set<string>>()
/** siblings a record names although the shared parents are unknown */
const namedSiblings = new Map<string, Set<string>>()

function pair(a?: string | null, b?: string | null) {
  if (!a || !b || a === b) return
  link(partnerMap, a, b)
  link(partnerMap, b, a)
}
for (const [child, both] of Object.entries(parents)) {
  for (const parent of both ?? []) if (parent && people[child]) link(childMap, parent, child)
}
for (const [a, b] of tree.partners ?? []) pair(a, b)
for (const both of Object.values(parents)) pair(both?.[0], both?.[1])
for (const [id, person] of Object.entries(people)) {
  for (const child of person.children ?? []) if (people[child]) link(childMap, id, child)
  for (const sibling of person.sib ?? []) {
    if (!people[sibling]) continue
    link(namedSiblings, id, sibling)
    link(namedSiblings, sibling, id)
  }
}
const children = new Map([...childMap].map(([id, list]) => [id, [...list].sort(byBirth)]))

export const childrenOf = (id: string) => children.get(id) ?? []
export const knownChildren = (id: string) => childrenOf(id).filter(isKnown)
export const partnersOf = (id: string) => [...(partnerMap.get(id) ?? [])].filter(isKnown)
export function siblingsOf(id: string): string[] {
  const found = new Set<string>()
  for (const parent of parentsOf(id)) if (parent) childrenOf(parent).forEach((child) => found.add(child))
  namedSiblings.get(id)?.forEach((sibling) => found.add(sibling))
  found.delete(id)
  return [...found].filter(isKnown)
}
export const siblingSearch = (id: string) => tree.siblings?.[id] ?? null

/** one shared parent, and the other one known to differ (or marked "half") */
export function isHalfSibling(a: string, b: string): boolean {
  const [x, y] = [parentsOf(a), parentsOf(b)]
  const shared = [0, 1].filter((i) => x[i] && x[i] === y[i]).length
  const differ = [0, 1].some((i) => x[i] && y[i] && x[i] !== y[i])
  return shared === 1 && (!!(people[a].half || people[b].half) || differ)
}

type Generations = Record<string, number>
const cached = <T>(make: (id: string) => T) => {
  const cache = new Map<string, T>()
  return (id: string): T => {
    if (!cache.has(id)) cache.set(id, make(id))
    return cache.get(id)!
  }
}

function walk(from: string, next: (id: string) => (string | null)[], limit = Infinity): Generations {
  const found: Generations = { [from]: 0 }
  const queue = [from]
  for (const id of queue) {
    if (found[id] >= limit) continue
    for (const other of next(id)) {
      if (!other || !people[other] || other in found) continue
      found[other] = found[id] + 1
      queue.push(other)
    }
  }
  return found
}

/** the person and every ancestor, with the generation (0 = the person) */
export const ancestorsOf = cached((id) => walk(id, parentsOf))
/** down to great-great-grandchildren */
export const descendantsOf = cached((id) => walk(id, childrenOf, 4))

/** siblings of the person (generation 0) and of every ancestor (1 = uncles and aunts), closest link first */
export const collateralsOf = cached((id) => {
  const ancestors = ancestorsOf(id)
  const found: Record<string, { generation: number; via: string }> = {}
  for (const via of Object.keys(ancestors).sort((a, b) => ancestors[a] - ancestors[b])) {
    for (const sibling of siblingsOf(via)) {
      if (!(sibling in ancestors) && !found[sibling]) found[sibling] = { generation: ancestors[via], via }
    }
  }
  return found
})

/** nephews and cousins: the descendants of those siblings; down = steps below the sibling */
export const kinOf = cached((id) => {
  const siblings = collateralsOf(id)
  const known = { ...ancestorsOf(id), ...descendantsOf(id) }
  const found: Record<string, { generation: number; down: number; via: string }> = {}
  for (const [sibling, { generation, via }] of Object.entries(siblings)) {
    for (const [child, down] of Object.entries(descendantsOf(sibling))) {
      if (down && !(child in known) && !siblings[child]) found[child] ??= { generation, down, via }
    }
  }
  return found
})

/** shortest way up from a person to an ancestor, ancestor first */
export function pathUp(from: string, to: string): string[] | null {
  const previous: Record<string, string | null> = { [from]: null }
  const queue = [from]
  for (const id of queue) {
    if (id === to) break
    for (const parent of parentsOf(id)) {
      if (!parent || parent in previous) continue
      previous[parent] = id
      queue.push(parent)
    }
  }
  if (!(to in previous)) return null
  const path: string[] = []
  for (let id: string | null = to; id !== null; id = previous[id]) path.push(id)
  return path
}
