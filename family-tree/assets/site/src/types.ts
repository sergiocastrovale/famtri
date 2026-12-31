export type Status = 'ok' | 'prov' | 'family' | 'unk' | 'inf'
export type Grade = 'proven' | 'prob' | 'poss' | 'unres' | 'disp' | 'fam' | 'inf' | 'unk'
export type DocType = 'b' | 'c' | 'o' | 'x'
export type SiblingState = 'complete' | 'partial' | 'none' | 'unsearched'
/** date, title, short text (HTML), document key */
export type PersonDoc = [date: string, title: string, text?: string, key?: string | null]
export type Parents = [father: string | null, mother: string | null]

export interface Person {
  name: string
  sur: string
  nick?: string
  sex?: 'm' | 'f'
  status?: Status
  grade?: Grade
  direct?: boolean
  role?: string
  born?: string
  died?: string
  place?: string
  placeKey?: string
  photo?: string
  half?: number
  sib?: string[]
  children?: string[]
  docs?: PersonDoc[]
}

/** The part of a person only the card shows (data/cards.json) */
export interface CardDetail {
  src?: string
  note?: string
  link?: string
  gradeWhy?: string
  ruledOut?: RuledOut[]
}

/** Someone who looked like this person, or like a parent, and is not */
export interface RuledOut {
  who: string
  why: string
  src?: string
  url?: string
}

export interface Doc {
  title: string
  when?: string
  type?: DocType
  about?: string
}

/** The part of a document only the viewer shows (data/docs.json) */
export interface DocDetail {
  ref?: string
  url?: string
  viewer?: string
  page?: string
  files?: string[]
  imgs?: string[]
  lines?: string[]
  margin?: string[]
  plain?: string
}

export interface Story {
  rank?: number
  title: string
  text: string
  quote?: string
  deduction?: string
  doc?: string
  person?: string
}

export interface PressItem {
  date: string
  source?: string
  title: string
  text?: string
  doc?: string
  url?: string
  people?: string[]
}

export interface Place {
  name: string
  lat?: number
  lon?: number
  people?: string[]
}

export interface Tree {
  lang?: string
  title?: string
  footer?: string
  root: string
  focus?: string
  home?: string
  people: Record<string, Person>
  parents?: Record<string, Parents>
  partners?: [string, string][]
  siblings?: Record<string, [SiblingState, string?]>
  places?: Record<string, Place>
  docs?: Record<string, Doc>
  stories?: Story[]
  press?: PressItem[]
  history?: [from: number, to: number | string, label?: string][]
  groups?: [string, string[]][]
  /** width and height of the full image, and a version that changes with it */
  images: Record<string, [width: number, height: number, version: string]>
}
