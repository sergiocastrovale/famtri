/** Vercel runs this before every request, static files included. */
import { next } from '@vercel/functions'
import { guard } from './auth.js'

export default async function middleware(request: Request) {
  return (await guard(request, process.env)) ?? next()
}

export const config = { runtime: 'nodejs' }
