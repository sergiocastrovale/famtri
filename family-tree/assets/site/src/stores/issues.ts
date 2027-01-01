/** What is not settled yet, and what the owner answered. Only in `npm run dev`: see vite.config.ts. */
import { computed, ref } from 'vue'
import { useIssues } from '../data/tree'
import { peopleIn } from '../lib/docs'
import type { Answer, AnswerChoice, Issue } from '../types'
import { isRoot, scope } from './focus'

export const answers = ref<Record<string, Answer>>({})
/** the last answer could not be saved */
export const failed = ref(false)

const address = `${import.meta.env.BASE_URL}answers`
export async function loadAnswers() {
  try {
    const reply = await fetch(address)
    if (!reply.ok) throw new Error(String(reply.status))
    answers.value = await reply.json()
  } catch {
    failed.value = true
  }
}
/** choice null takes the answer back */
export async function answer(ids: string[], choice: AnswerChoice | null, text = '') {
  try {
    const reply = await fetch(address, {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ ids, choice, text }),
    })
    if (!reply.ok) throw new Error(String(reply.status))
    answers.value = await reply.json()
    failed.value = false
  } catch {
    failed.value = true
  }
  return !failed.value
}

/** the issues of the people on the page; what was written by hand belongs to the root's own view */
export const issuesHere = computed(() =>
  (useIssues().value ?? []).filter((issue) => {
    if (issue.kind === 'question' || issue.kind === 'document') return isRoot.value
    const who = issue.person ? [issue.person] : peopleIn(issue.doc)
    return who.length ? who.some((id) => scope.value.has(id)) : isRoot.value
  }),
)

/** one screen of the page: all the open issues of a person, one doubtful word, or one question */
export interface Item {
  key: string
  form: 'sex' | 'person' | 'reading' | 'question'
  issues: Issue[]
}
export function group(issues: Issue[]): Item[] {
  const items = new Map<string, Item>()
  for (const issue of issues) {
    const form =
      issue.kind === 'reading'
        ? 'reading'
        : issue.kind === 'question' || issue.kind === 'document'
          ? 'question'
          : issue.what === 'sex'
            ? 'sex'
            : 'person'
    const key = form === 'sex' ? 'sex' : form === 'person' ? issue.person! : issue.id
    if (!items.has(key)) items.set(key, { key, form, issues: [] })
    items.get(key)!.issues.push(issue)
  }
  return [...items.values()]
}
