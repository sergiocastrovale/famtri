import { tree } from '../data/tree'
import type { DocType } from '../types'
import { people } from './family'
import { yearOf } from './text'

export const docs = tree.docs ?? {}

/** who cites each document */
const cited = new Map<string, Set<string>>()
for (const [id, person] of Object.entries(people)) {
  for (const [, , , key] of person.docs ?? []) {
    if (!key || !docs[key]) continue
    if (!cited.has(key)) cited.set(key, new Set())
    cited.get(key)!.add(id)
  }
}
const citedLists = new Map([...cited].map(([key, ids]) => [key, [...ids]]))
export const peopleIn = (key?: string | null) => (key && citedLists.get(key)) || []

export const docYear = (key: string) => yearOf(docs[key].when)

/** every document, oldest first */
export const docKeys = Object.keys(docs).sort((a, b) => (docYear(a) ?? 9999) - (docYear(b) ?? 9999))

export function docType(key: string): DocType {
  const { type, title } = docs[key]
  if (type) return type
  if (/asamento|ispensa|arriage|edding/i.test(title)) return 'c'
  if (/atismo|ascimento|aptism|irth|hristening/i.test(title)) return 'b'
  return /bito|orte|alec|enterr|eath|urial/i.test(title) ? 'o' : 'x'
}
