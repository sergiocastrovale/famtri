#!/usr/bin/env node
/* Search the death notices of atesempre.pt (funeral homes, mostly north of Portugal, about 2015 to today).
   Many notices give the full name, birth date and place, and BOTH PARENTS: a way past the 1911 wall for people who died recently.

   node atesempre.mjs --name NAME --place TOWN [--name ... --place ...] [--grep "SURNAME|SURNAME"] [--out docs/atesempre] [--all]

   The site matches the name shown on the card, usually first and last name only: search the first name with the town and read the full names.
   --grep keeps the people whose full name or parents match; those pages are saved in --out (screenshot and text); without --grep nothing is saved. --all opens every person
   (default: only those whose card shows the first name searched). Addresses are not printed, and the condolence messages, which name living people, are not saved.
   Run one search at a time: in parallel the lists come back cut short. The site drops spouses: a married woman is found by her parents.
   The list is built by script, so curl sees nothing; each notice is a plain page. A search counts only when it ends with "read N of N":
   anything else was cut short and proves nothing. Needs Node 22+ and a headless Chromium (PATH, Playwright's cache or CHROME). */
import { spawn } from 'node:child_process'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

const args = process.argv.slice(2)
const every = (flag) => args.flatMap((a, i) => (a === flag ? [args[i + 1]] : []))
const names = every('--name'), places = every('--place'), out = every('--out')[0]
const grep = every('--grep')[0] ? new RegExp(every('--grep')[0], 'i') : null
if (!names.length) { console.log('usage: atesempre.mjs --name <first name> [--place <town>] [--grep <regex>] [--out <dir>] [--all]'); process.exit(1) }
function chromium() {
  if (process.env.CHROME) return process.env.CHROME
  for (const d of (process.env.PATH ?? '').split(':')) for (const n of ['chromium', 'chromium-browser', 'google-chrome', 'google-chrome-stable']) if (fs.existsSync(path.join(d, n))) return path.join(d, n)
  const cache = path.join(os.homedir(), '.cache/ms-playwright')
  for (const a of fs.existsSync(cache) ? fs.readdirSync(cache) : [])
    for (const b of fs.statSync(path.join(cache, a)).isDirectory() ? fs.readdirSync(path.join(cache, a)) : [])
      for (const n of ['headless_shell', 'chrome-headless-shell', 'chrome']) if (fs.existsSync(path.join(cache, a, b, n))) return path.join(cache, a, b, n)
  console.log('no Chromium found: set CHROME to its path'); process.exit(1)
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms))
const plain = (s) => (s ?? '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase()
const text = (h) => h.replace(/<(script|style|select)[\s\S]*?<\/\1>/g, ' ').replace(/<[^>]+>/g, '\n').replace(/&#(\d+);/g, (_, n) => String.fromCodePoint(n)).replace(/&nbsp;/g, ' ').replace(/&amp;/g, '&')
  .replace(/&([a-zA-Z])(acute|grave|circ|tilde|cedil);/g, (_, l, a) => (l + { acute: '\u0301', grave: '\u0300', circ: '\u0302', tilde: '\u0303', cedil: '\u0327' }[a]).normalize('NFC'))
  .split('\n').map((l) => l.replace(/\s+/g, ' ').trim()).filter(Boolean)
const port = 9300 + Math.floor(Math.random() * 500), profile = fs.mkdtempSync(path.join(os.tmpdir(), 'ats-'))
const browser = spawn(chromium(), ['--headless', '--no-sandbox', `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`, '--window-size=1200,1040', 'about:blank'], { stdio: 'ignore' })
let ws
for (let i = 0; i < 40 && !ws; i++) { try { ws = new WebSocket((await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find((x) => x.type === 'page').webSocketDebuggerUrl) } catch { await sleep(300) } }
await new Promise((r) => (ws.onopen = r))
let id = 0
const waiting = {}
ws.onmessage = (e) => { const m = JSON.parse(e.data); if (m.id) waiting[m.id]?.(m.result) }
const call = (method, params = {}) => new Promise((r) => { waiting[++id] = r; ws.send(JSON.stringify({ id, method, params })) })
const run = async (expression) => (await call('Runtime.evaluate', { expression, returnByValue: true }))?.result?.value
const list = `JSON.stringify([...document.querySelectorAll('a[href*="/pt/necrologia/"]')].filter(a => /necrologia\\/\\d+-/.test(a.href)).map(a => [a.href, (a.closest('li,article,.item,div')?.innerText ?? '')]))`
const seen = new Set()
await call('Page.enable')
for (let k = 0; k < names.length; k++) {
  const name = names[k], place = places[k] ?? places[0] ?? ''
  await call('Page.navigate', { url: `https://www.atesempre.pt/pt/necrologia/?f=${encodeURIComponent(name)}&l=${encodeURIComponent(place)}` })
  const found = new Map()
  await sleep(9000)   // the list arrives well after the page; the page itself always links one notice
  let before = ''
  for (let p = 1; p <= 40; p++) {
    let now = before
    for (let i = 0; i < 20 && now === before; i++) { now = (await run(list)) ?? ''; if (now === before) await sleep(700) }
    await sleep(1200)
    now = (await run(list)) ?? now
    if (now === before) break
    before = now
    for (const [href] of JSON.parse(now)) found.set(href.split('?')[0], 1)
    const pages = (((await run('document.body.innerText')) ?? '').match(/\b(\d+)\/(\d+)\b/) ?? []).slice(1).map(Number)
    if (!pages.length || pages[0] >= pages[1]) break
    await run("page('next')")
  }
  const slug = name.toLowerCase().replace(/[^a-z]/g, '')   // the site drops accented letters from its links: ceclia, jos, joo
  const urls = [...found.keys()].filter((u) => !seen.has(u) && (args.includes('--all') || u.split('/').pop().replace(/[^a-z]/g, '').includes(slug)))
  console.log(`## ${name}, ${place || 'everywhere'}: ${found.size} notices, ${urls.length} to open`)
  let read = 0
  for (const u of urls) {
    seen.add(u)
    let page = ''
    for (let i = 0; i < 3 && !page; i++) { try { page = await (await fetch(u, { signal: AbortSignal.timeout(60000) })).text() } catch { await sleep(3000) } }
    const lines = text(page)
    if (!lines.includes('nome:')) { console.log(`- NOT READ: ${u}`); continue }
    read++
    const f = (key) => { const i = lines.indexOf(key + ':'); return i < 0 ? '?' : lines[i + 1] }
    const dates = lines.filter((l) => /^\d{1,2} [a-zç]+ \d{4}$/i.test(l))
    const line = `${f('nome')} | ${dates[0] ?? '?'} – ${dates[1] ?? '?'} | ${f('naturalidade')} | pai: ${f('pai')} | mãe: ${f('mãe')}`
    if (grep && !grep.test(plain(line)) && !grep.test(line)) continue
    const remarks = f('observações')
    console.log(`- ${line}${remarks !== '?' && !/^Encomendar/.test(remarks) ? ` | ${remarks}` : ''}\n    ${u}`)
    if (out && grep) {
      fs.mkdirSync(out, { recursive: true })
      const file = `${out}/${u.split('/').pop()}`
      const start = lines.indexOf('nome:') - 4, end = lines.findIndex((l) => l.startsWith('Encomendar'))
      if (!fs.existsSync(file + '.txt')) fs.writeFileSync(file + '.txt', u + '\n' + lines.slice(Math.max(start, 0), end < 0 ? undefined : end).join('\n') + '\n')
      if (!fs.existsSync(file + '.png')) {
        await call('Page.navigate', { url: u })
        for (let i = 0; i < 60 && !/\nnome:/i.test((await run('document.body.innerText')) ?? ''); i++) await sleep(1000)
        await sleep(1500)
        fs.writeFileSync(file + '.png', Buffer.from((await call('Page.captureScreenshot', { format: 'png' })).data, 'base64'))
      }
    }
  }
  console.log(`   read ${read} of ${urls.length}`)
}
browser.kill()
await sleep(500)
fs.rmSync(profile, { recursive: true, force: true, maxRetries: 5 })
process.exit(0)
