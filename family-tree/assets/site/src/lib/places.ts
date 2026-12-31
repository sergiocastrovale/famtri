import { tree } from '../data/tree'
import { people } from './family'
import { yearOf } from './text'

export const places = tree.places ?? {}
export const isMapped = (key?: string | null): key is string => !!key && places[key]?.lat != null

const listed = new Map(
  Object.entries(places).flatMap(([key, place]) => (place.people ?? []).map((id) => [id, key])),
)

/** the place that lists the person, else their placeKey, else the longest place name in their "place" text */
export function placeOf(id: string): string | null {
  const person = people[id]
  if (listed.has(id)) return listed.get(id)!
  if (person.placeKey && places[person.placeKey]) return person.placeKey
  const text = (person.place ?? '').split(';')[0].toLowerCase()
  const found = Object.keys(places).filter(
    (key) => places[key].name && text.includes(places[key].name.toLowerCase()),
  )
  return found.sort((a, b) => places[b].name.length - places[a].name.length)[0] ?? null
}

/** earliest year a person appears, in a record or by birth */
export function firstYear(id: string): number | null {
  const years = [...(people[id].docs ?? []).map((entry) => entry[0]), people[id].born]
    .map(yearOf)
    .filter((y) => y !== null)
  return years.length ? Math.min(...years) : null
}
