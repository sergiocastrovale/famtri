#!/usr/bin/env node
/* Read the public FamilySearch page of a dead person and climb to the parents. No login.

   node familysearch_public.mjs <out-dir> <https://ancestors.familysearch.org/en/ID/name> [--up 4] [--spouse]

   node familysearch_public.mjs --search "Given names|Surnames" [--search ...]     look for a dead person by name (quick search, few results)

   Saves <ID>.txt (the text) and <ID>.png for each person; prints the relatives. --up: generations to climb.
   --spouse: climb from the husband or wife of the first person too.
   The pages are built by script and relatives open on a click, so curl and simple fetchers see nothing.
   People type these trees by hand: a page is a LEAD. "Sources (0)" means nobody attached a record. Prove each link in the registers.
   Living people are hidden by the site. Needs Node 22+ and a headless Chromium (PATH, Playwright's cache or CHROME). */
import { spawn } from 'node:child_process'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

const args = process.argv.slice(2)
const opt = (name) => { const i = args.indexOf(name); return i < 0 ? undefined : args.splice(i, 2)[1] }
const up = Number(opt('--up') ?? 3)
const also = args.includes('--spouse') && args.splice(args.indexOf('--spouse'), 1).length > 0
const searches = []
for (let q; (q = opt('--search')); ) searches.push(q)
const [out, first] = args
if (!first && !searches.length) { console.log('usage: familysearch_public.mjs <out-dir> <url> [--up 4] [--spouse]'); process.exit(1) }
if (first) fs.mkdirSync(out, { recursive: true })

function chromium() {
  if (process.env.CHROME) return process.env.CHROME
  const names = ['chromium', 'chromium-browser', 'google-chrome', 'google-chrome-stable']
  for (const d of (process.env.PATH ?? '').split(':')) for (const n of names) if (fs.existsSync(path.join(d, n))) return path.join(d, n)
  const cache = path.join(os.homedir(), '.cache/ms-playwright')
  for (const a of fs.existsSync(cache) ? fs.readdirSync(cache) : [])
    for (const b of fs.statSync(path.join(cache, a)).isDirectory() ? fs.readdirSync(path.join(cache, a)) : [])
      for (const n of ['headless_shell', 'chrome-headless-shell', 'chrome']) if (fs.existsSync(path.join(cache, a, b, n))) return path.join(cache, a, b, n)
  console.log('no Chromium found: set CHROME to its path'); process.exit(1)
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms))
const port = 9300 + Math.floor(Math.random() * 500)
const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'fs-'))
const browser = spawn(chromium(), ['--headless', '--no-sandbox', `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`, '--window-size=1200,2600', 'about:blank'], { stdio: 'ignore' })
let ws
for (let i = 0; i < 40 && !ws; i++) {
  try { ws = new WebSocket((await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find((x) => x.type === 'page').webSocketDebuggerUrl) } catch { await sleep(300) }
}
await new Promise((r) => (ws.onopen = r))
let id = 0
const waiting = {}
ws.onmessage = (e) => { const m = JSON.parse(e.data); if (m.id) waiting[m.id]?.(m.result) }
const call = (method, params = {}) => new Promise((r) => { waiting[++id] = r; ws.send(JSON.stringify({ id, method, params })) })
const run = async (expression) => (await call('Runtime.evaluate', { expression, returnByValue: true }))?.result?.value
const ready = async () => { for (let i = 0; i < 40; i++) { await sleep(500); if (await run("!!document.body && document.body.innerText.includes('Brief Life')")) break } await sleep(1500) }
const expand = "[...document.querySelectorAll('button,a')].filter(b => /^(view all|more)$/i.test(b.innerText.trim())).forEach(b => b.click())"
// each relative is a box whose title reads "Name 1887–1951 · ABCD-123": couples are in a <ul>, their children in the <ol> after it
const families = `JSON.stringify([...document.querySelectorAll('ul')].map(ul => {
  const read = (el) => [...(el?.querySelectorAll('[data-testid=person][title]') ?? [])].map(x => x.title)
  return { couple: read(ul), children: read(ul.parentElement.querySelector('ol')) } }).filter(f => f.couple.length))`
const person = (title) => { const [, name, years, pid] = title.match(/^(.*?)\s*((?:\S*\d{4}\S*|Deceased)?(?:–\S+)?)\s*·\s*([A-Z0-9-]+)$/) ?? [, title, '', '']; return { name, years, pid } }
const slug = (p) => `${p.name} ${p.years}`.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')
const address = (p) => `https://ancestors.familysearch.org/en/${p.pid}/${slug(p)}`

const seen = new Set()
async function visit(url, left) {
  const pid = url.match(/\/en\/([A-Z0-9-]+)/)?.[1]
  if (!pid || seen.has(pid)) return
  seen.add(pid)
  await call('Page.navigate', { url })
  await ready()
  await run(expand)
  await sleep(1200)
  const text = (await run('document.body.innerText')) ?? ''
  const all = [...new Map(JSON.parse((await run(families)) ?? '[]').map((f) => [f.couple.join(), f])).values()]
  if (!text.includes(pid)) return console.log(`\n## ${url}\ncould not be read`)
  if (!fs.existsSync(`${out}/${pid}.txt`)) fs.writeFileSync(`${out}/${pid}.txt`, `${url}\n${JSON.stringify(all, null, 1)}\n${text}`)
  if (!fs.existsSync(`${out}/${pid}.png`)) fs.writeFileSync(`${out}/${pid}.png`, Buffer.from((await call('Page.captureScreenshot', { format: 'png' })).data, 'base64'))
  console.log(`\n## ${url}\n${(text.split(/Brief Life History of [^\n]*\n/)[1] ?? '').split(/\n(?:MORE|LESS)\n|\nParents and|\nSpouse and/i)[0].trim()}\n  ${(text.match(/Sources \(\d+\)/) ?? [''])[0]}`)
  const parents = []
  for (const f of all) {
    const own = f.couple.some((t) => t.includes(pid))
    console.log(`  ${own ? 'couple ' : 'parents'}: ${f.couple.join(' + ')}\n     children: ${f.children.join(' | ')}`)
    if (!own) parents.push(...f.couple)
    if (also && seen.size === 1 && own) extra.push(...f.couple.filter((t) => !t.includes(pid)))
  }
  if (left > 0) for (const t of parents) await visit(address(person(t)), left - 1)
}
const extra = []
await call('Page.enable')
for (const q of searches) {
  const [given, surname] = q.split('|')
  await call('Storage.clearDataForOrigin', { origin: 'https://ancestors.familysearch.org', storageTypes: 'all' })
  await call('Page.navigate', { url: 'https://ancestors.familysearch.org/en/search' })
  for (let i = 0; i < 40 && !(await run("!!document.querySelector('input[name=\"self.surname.value\"]')")); i++) await sleep(500)
  await sleep(1500)
  for (const [name, value] of [['given', given], ['surname', surname ?? '']]) {
    await run(`(() => { const i = document.querySelector('input[name="self.${name}.value"]'); i.focus(); i.select() })()`)
    await call('Input.insertText', { text: value })
    await sleep(300)
  }
  await run("[...document.querySelectorAll('button')].find((b) => /^search$/i.test(b.innerText.trim())).click()")
  await sleep(8000)
  const links = JSON.parse((await run("JSON.stringify([...new Set([...document.querySelectorAll('a[href*=\"/en/\"]')].map((a) => a.href).filter((h) => /en\\/[A-Z0-9]{4}-[A-Z0-9]{3,4}/.test(h)))])")) ?? '[]')
  const text = (await run('document.body.innerText')) ?? ''
  console.log(`\n## search: ${q}\n${(text.split(/SEARCH OPTIONS\n/i)[1] ?? text).split(/Not finding what|FAMILY TREE SEARCH/)[0].replace(/No memories attached\.|\n+/g, ' · ').replace(/( · )+/g, ' · ').slice(0, 1500)}\n  ${links.join('\n  ')}`)
}
if (first) await visit(first, up)
for (const t of extra) await visit(address(person(t)), up)
browser.kill()
await sleep(500)
fs.rmSync(profile, { recursive: true, force: true, maxRetries: 5 })
process.exit(0)
