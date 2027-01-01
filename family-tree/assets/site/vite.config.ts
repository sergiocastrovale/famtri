import { readFileSync, writeFileSync } from 'node:fs'
import type { IncomingMessage, ServerResponse } from 'node:http'
import { resolve } from 'node:path'
import vue from '@vitejs/plugin-vue'
import { defineConfig, loadEnv, type Plugin } from 'vite'
import { guard, type Env } from './auth.ts'

/** the login reads the body of a POST, and it can only be read once: kept for who comes after */
const bodies = new WeakMap<IncomingMessage, string>()

/** the same login as on Vercel, for `npm run dev` and `npm run preview` */
function login(env: Env): Plugin {
  const check = async (req: IncomingMessage, res: ServerResponse, next: (error?: unknown) => void) => {
    try {
      const chunks: Buffer[] = []
      if (req.method === 'POST') for await (const chunk of req) chunks.push(chunk)
      const request = new Request(new URL(req.url ?? '/', `http://${req.headers.host}`), {
        method: req.method,
        headers: req.headers as Record<string, string>,
        body: req.method === 'POST' ? Buffer.concat(chunks).toString() : undefined,
      })
      bodies.set(req, Buffer.concat(chunks).toString())
      const answer = await guard(request, env)
      if (!answer) return next()
      // fromEntries alone would keep only the last cookie
      const cookies = answer.headers.getSetCookie()
      const headers = Object.fromEntries(answer.headers)
      res.writeHead(answer.status, cookies.length ? { ...headers, 'set-cookie': cookies } : headers)
      res.end(await answer.text())
    } catch (error) {
      next(error)
    }
  }
  return {
    name: 'login',
    configureServer: (server) => void server.middlewares.use(check),
    configurePreviewServer: (server) => void server.middlewares.use(check),
  }
}

const CHOICES = ['text', 'read', 'other', 'm', 'f', 'alive', 'dead', 'done', 'research', 'unknown']

/**
 * The owner's answers on the page "Por resolver", kept in answers.json next to tree.json. Only in `npm run dev`, on this
 * computer and behind the login. Nothing else is written: the assistant reads the file and changes the tree.
 */
function answers(): Plugin {
  const file = resolve(import.meta.dirname, '../answers.json')
  const read = (path: string, empty: unknown) => {
    try {
      return JSON.parse(readFileSync(path, 'utf8'))
    } catch (error) {
      if ((error as NodeJS.ErrnoException).code === 'ENOENT') return empty
      throw error
    }
  }
  return {
    name: 'answers',
    configureServer: (server) =>
      void server.middlewares.use('/answers', (req, res) => {
        const reply = (status: number, body: unknown) => {
          res.writeHead(status, { 'content-type': 'application/json', 'cache-control': 'no-store' })
          res.end(JSON.stringify(body))
        }
        try {
          const saved = read(file, {}) as Record<string, { applied: unknown }>
          if (req.method === 'GET') return reply(200, saved)
          const { origin, host } = req.headers
          const body = bodies.get(req) ?? ''
          if (req.method !== 'POST' || !origin || new URL(origin).host !== host) return reply(403, 'not allowed')
          if (body.length > 20_000) return reply(413, 'too long')
          const { ids, choice, text = '' } = JSON.parse(body)
          const open = new Set(
            read(resolve(import.meta.dirname, 'public/data/issues.json'), []).map(({ id }: { id: string }) => id),
          )
          if (!Array.isArray(ids) || !ids.length || !ids.every((id) => open.has(id))) return reply(400, 'unknown issue')
          // no choice takes the answer back
          if (choice !== null && (!CHOICES.includes(choice) || typeof text !== 'string')) return reply(400, 'bad answer')
          for (const id of ids) {
            if (choice === null) delete saved[id]
            else saved[id] = { choice, text: text.trim(), date: new Date().toISOString().slice(0, 10), applied: null } as never
          }
          writeFileSync(file, JSON.stringify(saved, null, 1) + '\n')
          reply(200, saved)
        } catch (error) {
          reply(400, String(error))
        }
      }),
  }
}

/** every page is named after the tree's root person; the login, which is public, can hide it (the data step writes both titles) */
function title(): Plugin {
  const escapes: Record<string, string> = { '&': '&amp;', '<': '&lt;', '>': '&gt;' }
  return {
    name: 'title',
    transformIndexHtml(html, { path }) {
      const data = JSON.parse(readFileSync(resolve(import.meta.dirname, 'public/data/tree.json'), 'utf8'))
      const text = String(path.endsWith('login.html') ? data.loginTitle : data.title).replace(/[&<>]/g, (c) => escapes[c]!)
      return html.replace(/<title>.*<\/title>/, () => `<title>${text}</title>`)
    },
  }
}

export default defineConfig(({ mode }) => ({
  plugins: [login(loadEnv(mode, import.meta.dirname, 'AUTH_')), answers(), title(), vue()],
  build: {
    rollupOptions: {
      input: ['index.html', 'login.html'].map((page) => resolve(import.meta.dirname, page)),
    },
  },
}))
