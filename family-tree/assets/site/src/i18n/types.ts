import type { AnswerChoice, DocType, Grade, IssueKind, IssueStep, SiblingState } from '../types'

export type PageName = 'tree' | 'stories' | 'docs' | 'press' | 'time' | 'map' | 'open' | 'list' | 'todo' | 'how'
/** Side of the family, seen from the person in the centre: a = father, b = mother */
export type Side = 'a' | 'b' | null

/** Every text of the site. To add a language, write one more file with this shape. */
export interface Strings {
  months: string[]
  nav: Record<PageName, string>
  relM: string[]
  relF: string[]
  gens: string[]
  descM: string[]
  descF: string[]
  uncle(generation: number, female: boolean): string
  /** nephews (generation 0) and cousins: down = steps below the sibling of that generation's ancestor */
  kin(generation: number, down: number, female: boolean): string
  half(female: boolean): string
  descN(count: number): string
  descH(count: number, name: string): string
  sib(female: boolean): string
  sibLaw(female: boolean): string
  partner(female: boolean): string
  inlaw(female: boolean): string
  ofP(relation: string, name: string): string
  anc(generation: number, female: boolean, side: Side): string
  You: string
  you: string
  centre: string
  parents: string
  children: string
  partners: string
  siblings: string
  sideA: string
  sideB: string
  fSelf: string
  fKids: string
  ext: [string, string]
  extL: string
  extT: [string, string]
  sibN(count: number): string
  sibSt: Record<SiblingState, string>
  sibTodo: string
  tr_more(count: number): string
  moreH(count: number, name: string): string
  tr_unc: Record<'wk' | 'fm', string>
  tr_fit: string
  tr_back: string
  tr_focus: string
  noSrc: string
  openDb: string
  ruledOut: string
  sourcesH: string
  search: string
  menu: string
  searchPh: string
  section: string
  docWord: string
  nothing: string
  pick_h: string
  pick_s: string
  pickPh(count: number): string
  pickMore(count: number): string
  pickNone: string
  g_you: string
  g_par: string
  g_other(name: string): string
  grade: Record<Grade, string>
  why: {
    direct: string
    proven(records: number): string
    prob1: string
    prob0: string
    poss: string
    fam: string
    inf: string
    unres: string
    disp: string
    unk: string
  }
  born: string
  died: string
  place: string
  side: string
  src: string
  unknown: string
  docsH: string
  seeDoc: string
  centreOn(name: string): string
  seeInTree(name: string): string
  stNone(name: string): string
  viaH(isRoot: boolean, name: string): string
  viaSelf(isRoot: boolean, name: string): string
  viaIs(who: string, relation: string, isRoot: boolean, name: string, female: boolean, side?: string): string
  dtypes: ['all' | DocType, string][]
  dwPh: string
  ofN(shown: number, total: number): string
  dwScope(name: string, extended: boolean): string
  transcription: string
  margin: string
  ref: string
  inTree: string
  whoAppears: string
  compare: string
  closeCmp: string
  openSrc: string
  openBook: string
  pageK: string
  filesK: string
  fullPage: string
  seeEntry: string
  imageN(number: number): string
  /** opens the handwriting of a transcription line */
  seeHand(line: number): string
  seeHandTip: string
  /** a word that could not be read for certain */
  doubt: {
    open: string
    reading: string
    other: string
    sure: string
    levels: Record<'high' | 'medium' | 'low', string>
  }
  prNone(name: string): string
  clip: string
  allYears: string
  mOff: string
  until(year: number): string
  mNone(name: string): string
  mN(count: number): string
  places: string
  above(count: number): string
  walk: string
  lsPh: string
  c_name: string
  c_gen: string
  c_side: string
  c_yr: string
  c_life: string
  c_nd: string
  backTo(name: string): string
  close: string
  unavailable: string
  previous: string
  next: string
  year: string
  zoomIn: string
  zoomOut: string
  todo: TodoTexts
  how: HowTexts
}

/** The page of what is not settled */
export interface TodoTexts {
  tabs: Record<'now' | 'later' | 'answered', string>
  all: string
  kinds: Record<IssueKind, string>
  what: Record<'missing' | 'uncertain', Record<string, string>>
  unconfirmed: string
  alive: string
  isAlive: string
  isDead: string
  sexQ: string
  man: string
  woman: string
  readQ: string
  readPh: string
  cannotRead: string
  knowPh: string
  save: string
  done: string
  research: string
  unknown: string
  skip: string
  change: string
  waiting: string
  applied(note: string): string
  choices: Record<AnswerChoice, string>
  tried: string
  steps: string
  do: Record<IssueStep, string>
  mail: string
  none: string
  siblings: string
  failed: string
}

/** The «how it works» page */
export interface HowTexts {
  lede: string
  /** figures of this tree, above the text */
  stats: { people: string; docs: string; strong: string }
  before: HowSection[]
  gradesH: string
  gradesLede: string
  grades: Record<Grade, string>
  after: HowSection[]
}
export interface HowSection {
  h: string
  p?: string
  items?: string[]
}
