/**
 * The login in front of the whole site: pages, data and images. It runs on the server
 * (middleware.ts on Vercel, vite.config.ts locally), never in the browser.
 */
export type Env = Record<string, string | undefined>

const COOKIE = 'ft_session'
/** the address asked for before logging in */
const BACK = 'ft_next'
const DAYS = 30
const OPEN = new Set(['/login.html', '/login.css'])
const encoder = new TextEncoder()

async function sign(text: string, secret: string) {
  const algorithm = { name: 'HMAC', hash: 'SHA-256' }
  const key = await crypto.subtle.importKey('raw', encoder.encode(secret), algorithm, false, ['sign'])
  const mac = new Uint8Array(await crypto.subtle.sign('HMAC', key, encoder.encode(text)))
  return Array.from(mac, (byte) => byte.toString(16).padStart(2, '0')).join('')
}

/** takes the same time wherever the two differ */
function same(a: string, b: string) {
  let differ = a.length ^ b.length
  for (let i = 0; i < a.length; i++) differ |= a.charCodeAt(i) ^ b.charCodeAt(i)
  return differ === 0
}

function redirect(request: Request, location: string, ...cookies: [string, string, number][]) {
  const headers = new Headers({ location, 'cache-control': 'no-store' })
  const secure = new URL(request.url).protocol === 'https:' ? '; Secure' : ''
  for (const [name, value, maxAge] of cookies) {
    headers.append(
      'set-cookie',
      `${name}=${value}; Path=/; HttpOnly; SameSite=Lax; Max-Age=${maxAge}${secure}`,
    )
  }
  return new Response(null, { status: 303, headers })
}

const cookieOf = (request: Request, name: string) =>
  (request.headers.get('cookie') ?? '').match(new RegExp(`(?:^|;\\s*)${name}=([^;]*)`))?.[1]

/** only an address on this site: "//host" and "/\\host" would leave it */
function backTo(request: Request) {
  try {
    const path = decodeURIComponent(cookieOf(request, BACK) ?? '')
    return /^\/(?![\/\\])[\x21-\x7e]*$/.test(path) ? path : '/'
  } catch {
    return '/'
  }
}

/** The answer to give instead of the file asked for, or null to let the request through. */
export async function guard(request: Request, env: Env): Promise<Response | null> {
  const { AUTH_USER: user, AUTH_PASSWORD: password, AUTH_SECRET: secret } = env
  // without credentials nothing is served
  if (!user || !password || !secret) return new Response('Login is not configured', { status: 503 })
  const { pathname, search } = new URL(request.url)
  // a new user name or password ends every session
  const token = (expires: string) => sign(`${expires}\n${user}\n${password}`, secret)

  if (pathname === '/login' && request.method === 'POST') {
    const form = new URLSearchParams(await request.text())
    const [given, wanted] = await Promise.all([
      sign(`${form.get('user')}\n${form.get('password')}`, secret),
      sign(`${user}\n${password}`, secret),
    ])
    if (!same(given, wanted)) return redirect(request, '/login.html?error')
    const maxAge = DAYS * 24 * 60 * 60
    const expires = String(Math.floor(Date.now() / 1000) + maxAge)
    return redirect(
      request,
      backTo(request),
      [COOKIE, `${expires}.${await token(expires)}`, maxAge],
      [BACK, '', 0],
    )
  }
  if (pathname === '/logout') return redirect(request, '/login.html', [COOKIE, '', 0])
  if (OPEN.has(pathname)) return null

  const [, expires, mac] = cookieOf(request, COOKIE)?.match(/^(\d+)\.([0-9a-f]+)$/) ?? []
  if (expires && +expires > Date.now() / 1000 && same(mac, await token(expires))) return null

  const wantsPage = pathname === '/' || request.headers.get('accept')?.includes('text/html')
  if (!wantsPage) return new Response('Unauthorized', { status: 401 })
  return redirect(request, '/login.html', [BACK, encodeURIComponent(pathname + search), 600])
}
