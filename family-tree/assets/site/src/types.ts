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

/** A piece of a scan: image key, then left, top, right and bottom from 0 to 1 */
export type Box = [image: string, x0: number, y0: number, x1: number, y1: number]

/** A [?] of the transcription: the possible readings and where the word is */
export interface Doubt {
  /** the field, the line, and which [?] of that line */
  at: ['lines' | 'margin', number, number]
  boxes?: Box[]
  reading?: string
  other?: string
  sure?: 'high' | 'medium' | 'low'
}

/** Where the handwriting is (scripts/mark_lines.py) */
export interface Marks {
  entry?: Box[]
  /** one list per transcription line; empty when it was not located */
  lines?: Box[][]
  margin?: Box[][]
  doubts?: Doubt[]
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
  marks?: Marks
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

export type IssueKind = 'question' | 'reading' | 'alive' | 'document' | 'missing' | 'uncertain' | 'unconfirmed'
export type IssueStep = 'read' | 'vpn' | 'download' | 'request' | 'research' | 'ask'

/** Something not settled (data/issues.json, made by scripts/issues.py) */
export interface Issue {
  id: string
  kind: IssueKind
  /** the owner can answer it without research */
  now: boolean
  person?: string
  doc?: string
  at?: Doubt['at']
  what?: string
  value?: string
  /** may be living: ask, never search */
  living?: boolean
  why?: string
  ask?: string
  tried?: string[]
  steps?: { do: IssueStep; text: string; url?: string; mail?: string }[]
}

export type AnswerChoice =
  'text' | 'read' | 'other' | 'm' | 'f' | 'alive' | 'dead' | 'done' | 'research' | 'unknown'
export interface Answer {
  choice: AnswerChoice
  text: string
  date: string
  applied: { date: string; note: string } | null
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
  /** how many things are not settled; only in `npm run dev` */
  issues?: number
  /** width and height of the full image, and a version that changes with it */
  images: Record<string, [width: number, height: number, version: string]>
}
