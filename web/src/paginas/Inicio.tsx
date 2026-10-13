import { useQuery } from '@tanstack/react-query'

import { api, pedir } from '../lib/api'

export function Inicio() {
  const yo = useQuery({ queryKey: ['yo'], queryFn: () => pedir(api.GET('/yo')) })

  return (
    <section className="space-y-4">
      <h1 className="text-xl font-bold">Inicio</h1>
      <div className="tarjeta">
        {yo.isPending && <p className="text-slate-500">Cargando…</p>}
        {yo.isError && (
          <p className="aviso-error" role="alert">
            {yo.error.message}
          </p>
        )}
        {yo.data && (
          <p>
            Sesión iniciada como <strong>{yo.data.email}</strong>.
          </p>
        )}
      </div>
    </section>
  )
}
