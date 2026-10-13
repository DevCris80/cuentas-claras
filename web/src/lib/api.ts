import createClient from 'openapi-fetch'

import type { paths } from '../api/schema'
import { supabase } from './supabase'

/** Cliente tipado de la API, generado desde su OpenAPI (`npm run gen:api`). */
export const api = createClient<paths>({ baseUrl: import.meta.env.VITE_API_URL || '/api' })

api.use({
  async onRequest({ request }) {
    const { data } = await supabase.auth.getSession()
    if (data.session) {
      request.headers.set('Authorization', `Bearer ${data.session.access_token}`)
    }
    return request
  },
})

export class ErrorDeApi extends Error {
  readonly status: number

  constructor(status: number, mensaje: string) {
    super(mensaje)
    this.status = status
  }
}

function mensajeDe(error: unknown, status: number): string {
  const detalle = (error as { detail?: unknown } | undefined)?.detail
  if (typeof detalle === 'string') return detalle
  if (Array.isArray(detalle)) {
    const mensajes = detalle.map((d) => (d as { msg?: string }).msg).filter(Boolean)
    if (mensajes.length) return mensajes.join('. ')
  }
  return `La API respondió con un error (${status})`
}

/**
 * Convierte la respuesta de `api.GET/POST/...` en el dato, o lanza `ErrorDeApi`.
 * Pensado para usarse como `queryFn` / `mutationFn` de TanStack Query.
 */
export async function pedir<T>(
  llamada: Promise<{ data?: T; error?: unknown; response: Response }>,
): Promise<T> {
  const { data, error, response } = await llamada
  if (!response.ok) throw new ErrorDeApi(response.status, mensajeDe(error, response.status))
  return data as T
}
