import { shallowRef } from 'vue'
import type { CardDetail, DocDetail, Issue, Tree } from '../types'

const base = import.meta.env.BASE_URL

async function get<T>(name: string): Promise<T> {
  const answer = await fetch(`${base}data/${name}.json`)
  if (!answer.ok) throw new Error(`${name}.json: ${answer.status}`)
  return answer.json()
}

/** Set once by loadTree, before the app (and every module that reads it) is loaded. */
export let tree: Tree

export async function loadTree() {
  tree = await get<Tree>('tree')
}

/** Data fetched the first time something asks for it; null until it arrives. */
function lazy<T>(name: string) {
  const data = shallowRef<T | null>(null)
  let started = false
  return () => {
    if (!started) {
      started = true
      get<T>(name).then(
        (value) => (data.value = value),
        () => (started = false),
      )
    }
    return data
  }
}

export const useCardDetails = lazy<Record<string, CardDetail>>('cards')
export const useDocDetails = lazy<Record<string, DocDetail>>('docs')
/** only in `npm run dev` */
export const useIssues = lazy<Issue[]>('issues')

const url = (folder: string, key: string, ext: string) =>
  `${base}img/${folder}/${encodeURIComponent(key)}.${ext}?${tree.images[key]?.[2]}`
export const hasImage = (key?: string | null): key is string => !!key && key in tree.images
export const fullImage = (key: string) => url('full', key, 'jpg')
export const thumbImage = (key: string) => url('thumb', key, 'webp')
export const imageSize = (key: string) => ({ width: tree.images[key]?.[0], height: tree.images[key]?.[1] })
