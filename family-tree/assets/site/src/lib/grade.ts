/** How well each person is proven (Genealogical Proof Standard) */
import { t } from '../i18n'
import type { Grade } from '../types'
import { docs } from './docs'
import { people } from './family'

const records = (id: string) =>
  new Set((people[id].docs ?? []).map((entry) => entry[3]).filter((key) => key && docs[key])).size

export function gradeOf(id: string): Grade {
  const person = people[id]
  if (person.grade) return person.grade
  if (person.status === 'unk' || person.status === 'inf') return person.status
  if (person.status === 'family') return 'fam'
  if (person.status === 'prov') return 'poss'
  return person.direct || records(id) >= 2 ? 'proven' : 'prob'
}

export function gradeReason(id: string): string {
  const grade = gradeOf(id)
  const count = records(id)
  if (grade === 'proven') return people[id].direct ? t.why.direct : t.why.proven(count)
  if (grade === 'prob') return count ? t.why.prob1 : t.why.prob0
  return t.why[grade]
}

/** source not confirmed: "fm" = only the family told us, "wk" = weak record, null = confirmed */
export function weakSource(id: string): 'fm' | 'wk' | null {
  const grade = gradeOf(id)
  if (grade === 'fam') return 'fm'
  return ['poss', 'unres', 'inf', 'disp'].includes(grade) ? 'wk' : null
}
