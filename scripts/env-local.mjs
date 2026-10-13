// Escribe web/.env.local con la clave pública del stack local de Supabase.
import { writeFileSync } from 'node:fs'
import { resolve } from 'node:path'

import { estadoSupabase, RAIZ } from './supabase-local.mjs'

const { ANON_KEY } = estadoSupabase()
const destino = resolve(RAIZ, 'web/.env.local')
writeFileSync(destino, `VITE_SUPABASE_ANON_KEY=${ANON_KEY}\n`)
console.log(`Escrito ${destino}`)
