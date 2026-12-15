import { execSync } from 'node:child_process'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

export const RAIZ = resolve(dirname(fileURLToPath(import.meta.url)), '..')

/** Variables del stack local de Supabase (`supabase status`). Requiere `npm run stack`. */
export function estadoSupabase() {
  let salida
  try {
    // Con shell: en Windows `npx` es un `.cmd` y Node no lo ejecuta directamente.
    salida = execSync('npx supabase status -o env', {
      cwd: RAIZ,
      encoding: 'utf8',
      stdio: ['ignore', 'pipe', 'ignore'],
    })
  } catch {
    console.error('El stack local de Supabase no está corriendo. Corre `npm run stack` primero.')
    process.exit(1)
  }
  return Object.fromEntries(
    salida
      .split('\n')
      .filter((linea) => linea.includes('='))
      .map((linea) => {
        const [clave, ...resto] = linea.split('=')
        return [clave, resto.join('=').replace(/^"|"$/g, '')]
      }),
  )
}
