import { t } from '../i18n'

/** first year in a free-text date */
export function yearOf(date?: string | null): number | null {
  const found = String(date ?? '').match(/(1[0-9]\d\d|20\d\d)/)
  return found ? +found[1] : null
}

/** "1843-03-05" as "5 mar 1843"; anything else as it is */
export function formatDate(date: string): string {
  const found = date.match(/^(\d{4})-(\d\d)(?:-(\d\d))?$/)
  if (!found) return date
  const [, year, month, day] = found
  return `${day ? +day + ' ' : ''}${t.months[+month - 1]} ${year}`
}

/** lower case without accents, for searching */
export const plain = (text: string) =>
  text
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()

export interface MarkedPart {
  text: string
  /** set when the text is a name: what that person is in the record */
  role?: string
}

/** split a transcription line on its [[Name|role]] tags */
export function parseMarks(line: string): MarkedPart[] {
  const parts: MarkedPart[] = []
  let end = 0
  for (const found of line.matchAll(/\[\[((?:\[\?\]|[^|\]])+)\|([^\]]*)\]\]/g)) {
    if (found.index > end) parts.push({ text: line.slice(end, found.index) })
    parts.push({ text: found[1], role: found[2] })
    end = found.index + found[0].length
  }
  if (end < line.length) parts.push({ text: line.slice(end) })
  return parts
}
