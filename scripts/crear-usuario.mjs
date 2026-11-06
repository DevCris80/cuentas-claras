// Crea un usuario en Supabase Auth. No hay registro público (ver issue #1): el único
// usuario se crea a mano. Por defecto apunta al stack local; para otro proyecto (por ejemplo
// el de producción, lo hace `scripts/desplegar-api.sh`) define SUPABASE_URL y
// SUPABASE_SERVICE_ROLE_KEY (la clave secreta del proyecto) en el entorno.
//
//   npm run usuario -- correo@ejemplo.com 'una-contraseña'
import { estadoSupabase } from './supabase-local.mjs'

const [email, password] = process.argv.slice(2)
if (!email || !password) {
  console.error("Uso: npm run usuario -- <correo> '<contraseña>'")
  process.exit(1)
}

const { API_URL, SERVICE_ROLE_KEY } =
  process.env.SUPABASE_URL && process.env.SUPABASE_SERVICE_ROLE_KEY
    ? { API_URL: process.env.SUPABASE_URL, SERVICE_ROLE_KEY: process.env.SUPABASE_SERVICE_ROLE_KEY }
    : estadoSupabase()
const headers = { apikey: SERVICE_ROLE_KEY, 'Content-Type': 'application/json' }
// Las claves secretas nuevas (`sb_secret_...`) no son JWT y solo van en `apikey`.
if (SERVICE_ROLE_KEY.startsWith('eyJ')) headers.Authorization = `Bearer ${SERVICE_ROLE_KEY}`
const respuesta = await fetch(`${API_URL}/auth/v1/admin/users`, {
  method: 'POST',
  headers,
  body: JSON.stringify({ email, password, email_confirm: true }),
})
const cuerpo = await respuesta.json()
if (!respuesta.ok) {
  console.error(`No se pudo crear el usuario: ${cuerpo.msg ?? respuesta.statusText}`)
  process.exit(1)
}
console.log(`Usuario creado: ${cuerpo.email} (${cuerpo.id})`)
