import { type FormEvent, useState } from 'react'
import { Navigate } from 'react-router'

import { Marca } from '../componentes/Marca'
import { SelectorDeTema } from '../componentes/SelectorDeTema'
import { Alert, AlertDescription } from '../componentes/ui/alert'
import { Button } from '../componentes/ui/button'
import { Card } from '../componentes/ui/card'
import { Input } from '../componentes/ui/input'
import { Label } from '../componentes/ui/label'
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
    <main className="relative mx-auto flex min-h-dvh max-w-sm flex-col justify-center px-4 py-12">
      <div className="absolute top-4 right-4">
        <SelectorDeTema />
      </div>

      <div className="mb-7 flex items-center gap-3">
        <Marca className="size-12 shrink-0" />
        <div className="min-w-0">
          <h1 className="text-2xl font-semibold tracking-tight">Cuentas Claras</h1>
          <p className="text-secundario">Inicia sesión para ver tus finanzas.</p>
        </div>
      </div>

      <Card className="p-5">
        <form onSubmit={iniciarSesion} className="space-y-4">
          <div>
            <Label htmlFor="email">Correo</Label>
            <Input
              id="email"
              type="email"
              autoComplete="username"
              autoCapitalize="none"
              spellCheck={false}
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />
          </div>
          <div>
            <Label htmlFor="password">Contraseña</Label>
            <Input
              id="password"
              type="password"
              autoComplete="current-password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </div>
          {error && (
            <Alert variant="destructivo">
              <AlertDescription>{error}</AlertDescription>
            </Alert>
          )}
          <Button className="w-full" type="submit" disabled={enviando}>
            {enviando ? 'Entrando…' : 'Entrar'}
          </Button>
        </form>
      </Card>
    </main>
  )
}
