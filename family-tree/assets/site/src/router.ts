import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router'
import { tree } from './data/tree'
import type { PageName } from './i18n/types'

const page = (name: PageName, component: RouteRecordRaw['component']) =>
  ({ path: `/${name}/:person?`, name, component }) as RouteRecordRaw

const all: RouteRecordRaw[] = [
  page('tree', () => import('./pages/TreePage.vue')),
  page('stories', () => import('./pages/StoriesPage.vue')),
  page('docs', () => import('./pages/DocumentsPage.vue')),
  page('press', () => import('./pages/PressPage.vue')),
  page('time', () => import('./pages/TimelinePage.vue')),
  page('map', () => import('./pages/MapPage.vue')),
  page('open', () => import('./pages/PedigreePage.vue')),
  page('list', () => import('./pages/ListPage.vue')),
  page('todo', () => import('./pages/TodoPage.vue')),
  page('how', () => import('./pages/HowPage.vue')),
]

/** pages with nothing to show are left out */
const empty = new Set<PageName>()
if (!tree.press?.length) empty.add('press')
if (!tree.stories?.length) empty.add('stories')
if (!Object.values(tree.places ?? {}).some((place) => place.lat != null)) empty.add('map')
// only in `npm run dev`, where the answers can be saved
if (!tree.issues) empty.add('todo')
const routes = all.filter((route) => !empty.has(route.name as PageName))

// links shared while the page still lived after a #
if (location.hash.startsWith('#/')) history.replaceState(history.state, '', location.hash.slice(1))

export const pageNames = routes.map((route) => route.name as PageName)

export const router = createRouter({
  // /page/person: the server answers every such address with index.html (vercel.json)
  history: createWebHistory(import.meta.env.BASE_URL),
  // opening or closing a person card leaves the page where it was
  scrollBehavior: (to, from) =>
    to.name === from.name && to.params.person !== from.params.person ? false : { top: 0 },
  routes: [...routes, { path: '/:rest(.*)*', redirect: (to) => ({ name: 'tree', query: to.query }) }],
})
