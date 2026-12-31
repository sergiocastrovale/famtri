import { t } from '../i18n'
import type { Side } from '../i18n/types'
import {
  ancestorsOf,
  collateralsOf,
  descendantsOf,
  firstName,
  isFemale,
  isHalfSibling,
  kinOf,
  parentsOf,
  partnersOf,
  people,
  root,
} from './family'

/** which side of the centre person's family somebody is on */
export function sideOf(id: string, centre: string): Side {
  const [father, mother] = parentsOf(centre)
  if (father && id in ancestorsOf(father)) return 'a'
  if (mother && id in ancestorsOf(mother)) return 'b'
  const link = collateralsOf(centre)[id] ?? kinOf(centre)[id]
  return link?.generation ? sideOf(link.via, centre) : null
}
export const sideName = (side: Side) => (side === 'a' ? t.sideA : t.sideB)

/** what somebody is to the centre person: "avô paterno", "tia-bisavó · lado da mãe" */
export function relation(id: string, centre: string): string {
  if (id === centre) return centre === root ? t.You : t.centre
  const female = isFemale(id)
  const uncle = (generation: number, via: string, base: string) => {
    const side = sideOf(via, base)
    return t.uncle(generation, female) + (side ? ` · ${sideName(side).toLowerCase()}` : '')
  }
  const up = ancestorsOf(centre)[id]
  if (up !== undefined) return t.anc(up, female, sideOf(id, centre))
  const down = descendantsOf(centre)[id]
  if (down) return (female ? t.descF : t.descM)[down - 1] ?? ''
  if (partnersOf(centre).includes(id)) return t.partner(female)
  const link = collateralsOf(centre)[id]
  if (link) {
    if (link.generation) return uncle(link.generation, link.via, centre)
    return (isHalfSibling(id, centre) ? t.half : t.sib)(female)
  }
  const kin = kinOf(centre)[id]
  if (kin) {
    const side = sideOf(id, centre)
    return t.kin(kin.generation, kin.down, female) + (side ? ` · ${sideName(side).toLowerCase()}` : '')
  }
  for (const partner of partnersOf(centre)) {
    const above = ancestorsOf(partner)[id]
    if (above === 1) return t.inlaw(female)
    if (above) return t.ofP(t.anc(above, female, sideOf(id, partner)), firstName(partner))
    const theirs = collateralsOf(partner)[id]
    if (theirs?.generation) return t.ofP(uncle(theirs.generation, theirs.via, partner), firstName(partner))
    if (theirs) return t.sibLaw(female)
  }
  return people[id].role ?? ''
}
/** the relation without the side of the family */
export const shortRelation = (id: string, centre: string) => relation(id, centre).split(' · ')[0]
/** father, grandfather, great-grandfather… by generation */
export const ancestorWord = (generation: number, female: boolean) =>
  (female ? t.relF : t.relM)[generation - 1] ?? ''
