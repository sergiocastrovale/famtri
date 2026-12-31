import { readFileSync } from 'node:fs'
import type { IncomingMessage, ServerResponse } from 'node:http'
import { resolve } from 'node:path'
import vue from '@vitejs/plugin-vue'
import { defineConfig, loadEnv, type Plugin } from 'vite'
import { guard, type Env } from './auth.ts'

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
  plugins: [login(loadEnv(mode, import.meta.dirname, 'AUTH_')), title(), vue()],
  build: {
    rollupOptions: {
      input: ['index.html', 'login.html'].map((page) => resolve(import.meta.dirname, page)),
    },
  },
}))
