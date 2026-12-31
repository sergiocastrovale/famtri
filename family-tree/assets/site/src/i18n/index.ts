import type { Strings } from './types'

/** Texts in the language of the tree. Set once by loadStrings, before the app is loaded. */
export let t: Strings

export async function loadStrings(lang = 'pt-PT') {
  const file = lang.startsWith('en') ? await import('./en') : await import('./pt')
  t = file.strings
}
