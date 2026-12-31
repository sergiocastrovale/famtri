import './styles/base.css'
import './styles/header.css'
import './styles/controls.css'
import { loadTree, tree } from './data/tree'
import { loadStrings } from './i18n'

// The data comes first: the app's modules read it as they load.
await loadTree()
await loadStrings(tree.lang)
document.documentElement.lang = tree.lang ?? 'pt-PT'
if (tree.title) document.title = tree.title
const { start } = await import('./app')
start()
