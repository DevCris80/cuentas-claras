import { createClient } from '@supabase/supabase-js'

// Solo se usa el módulo de auth (login y refresco de sesión). Los datos de negocio
// pasan únicamente por la API propia (ver docs/adr/0002).
const url = import.meta.env.VITE_SUPABASE_URL || window.location.origin
const claveAnonima = import.meta.env.VITE_SUPABASE_ANON_KEY

if (!claveAnonima) {
  throw new Error('Falta VITE_SUPABASE_ANON_KEY. Corre `npm run env` en la raíz del repo.')
}

export const supabase = createClient(url, claveAnonima)
