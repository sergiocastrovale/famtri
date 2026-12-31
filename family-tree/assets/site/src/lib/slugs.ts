/** The names people go by in the address: /list/maria-da-silva */
import { fullName, people } from './family'
import { plain } from './text'

const clean = (text: string) =>
  plain(text)
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-|-$/g, '')

const names = Object.keys(people).map((id) => ({ id, name: clean(fullName(id)) }))
const count: Record<string, number> = {}
for (const { name } of names) count[name] = (count[name] ?? 0) + 1

const slugs = new Map<string, string>()
const ids = new Map<string, string>()
for (const { id, name } of names) {
  // namesakes are told apart by the year of birth, then by the id
  const year = people[id].born?.match(/\d{4}/)?.[0]
  let slug = count[name] > 1 && year ? `${name}-${year}` : name
  if (!slug || ids.has(slug)) slug = [slug, clean(id)].filter(Boolean).join('-')
  slugs.set(id, slug)
  ids.set(slug, id)
}
// a link shared before a namesake was added still opens someone of that name
for (const { id, name } of names) if (name && !ids.has(name)) ids.set(name, id)

export const slugOf = (id: string) => slugs.get(id) ?? id
/** accepts a slug or a plain id */
export function idOf(slug: unknown): string | undefined {
  if (typeof slug !== 'string' || !slug) return
  return ids.get(slug) ?? (Object.hasOwn(people, slug) ? slug : undefined)
}
