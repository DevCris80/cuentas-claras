import { type FormEvent, useState } from 'react'
import { Navigate } from 'react-router'

import { supabase } from '../lib/supabase'
import { useSesion } from '../sesion'

export function Login() {
  const sesion = useSesion()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [enviando, setEnviando] = useState(false)

  if (sesion) return <Navigate to="/" replace />

  async function iniciarSesion(evento: FormEvent) {
    evento.preventDefault()
    setEnviando(true)
    setError(null)
    const { error } = await supabase.auth.signInWithPassword({ email, password })
    if (error) {
      setError(
        error.status === 400 ? 'Correo o contraseña incorrectos' : 'No se pudo iniciar sesión',
      )
    }
    setEnviando(false)
  }

  return (
    <main className="mx-auto flex min-h-dvh max-w-sm flex-col justify-center px-4">
      <h1 className="mb-1 text-2xl font-bold text-teal-800">Cuentas Claras</h1>
      <p className="mb-6 text-slate-600">Inicia sesión para ver tus finanzas.</p>
      <form onSubmit={iniciarSesion} className="tarjeta space-y-4">
        <div>
          <label className="etiqueta" htmlFor="email">
            Correo
          </label>
          <input
            id="email"
            className="campo"
            type="email"
            autoComplete="username"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
        </div>
        <div>
          <label className="etiqueta" htmlFor="password">
            Contraseña
          </label>
          <input
            id="password"
            className="campo"
            type="password"
            autoComplete="current-password"
            required
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
        </div>
        {error && (
          <p className="aviso-error" role="alert">
            {error}
          </p>
        )}
        <button className="boton w-full" type="submit" disabled={enviando}>
          {enviando ? 'Entrando…' : 'Entrar'}
        </button>
      </form>
    </main>
  )
}
