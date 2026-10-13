// Crea un usuario en el Supabase Auth local. No hay registro público (ver issue #1):
// el único usuario se crea a mano.
//
//   npm run usuario -- correo@ejemplo.com 'una-contraseña'
import { estadoSupabase } from './supabase-local.mjs'

const [email, password] = process.argv.slice(2)
if (!email || !password) {
  console.error("Uso: npm run usuario -- <correo> '<contraseña>'")
  process.exit(1)
}

const { API_URL, SERVICE_ROLE_KEY } = estadoSupabase()
const respuesta = await fetch(`${API_URL}/auth/v1/admin/users`, {
  method: 'POST',
  headers: {
    apikey: SERVICE_ROLE_KEY,
    Authorization: `Bearer ${SERVICE_ROLE_KEY}`,
    'Content-Type': 'application/json',
  },
  body: JSON.stringify({ email, password, email_confirm: true }),
})
const cuerpo = await respuesta.json()
if (!respuesta.ok) {
  console.error(`No se pudo crear el usuario: ${cuerpo.msg ?? respuesta.statusText}`)
  process.exit(1)
}
console.log(`Usuario creado: ${cuerpo.email} (${cuerpo.id})`)
