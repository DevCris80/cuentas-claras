import { useQueryClient } from '@tanstack/react-query'
import { Navigate, NavLink, Outlet } from 'react-router'

import { Marca } from './componentes/Marca'
import { SelectorDeTema } from './componentes/SelectorDeTema'
import { Button } from './componentes/ui/button'
import { supabase } from './lib/supabase'
import { useSesion } from './sesion'

/** Secciones de la barra de navegación. Cada pantalla nueva agrega aquí su entrada. */
const SECCIONES = [
  { ruta: '/movimientos', nombre: 'Movimientos' },
  { ruta: '/cuentas', nombre: 'Cuentas' },
  { ruta: '/transferencias', nombre: 'Transferir' },
  { ruta: '/categorias', nombre: 'Categorías' },
  { ruta: '/reportes', nombre: 'Reportes' },
]

/** Marco de las pantallas privadas: exige sesión y pone la navegación. */
export function Estructura() {
  const sesion = useSesion()
  const consultas = useQueryClient()

  if (sesion === undefined) return null
  if (sesion === null) return <Navigate to="/login" replace />

  async function cerrarSesion() {
    await supabase.auth.signOut()
    consultas.clear()
  }

  return (
    <div className="mx-auto flex min-h-dvh max-w-2xl flex-col">
      <header className="flex items-center justify-between gap-3 px-4 py-4">
        <div className="flex min-w-0 items-center gap-2.5">
          <Marca className="size-9 shrink-0" />
          <span className="truncate text-lg font-semibold tracking-tight">Cuentas Claras</span>
        </div>
        <div className="flex shrink-0 items-center gap-0.5">
          <SelectorDeTema />
          <Button variant="ghost" size="sm" onClick={cerrarSesion}>
            Cerrar sesión
          </Button>
        </div>
      </header>

      <main className="flex-1 px-4 pb-28">
        <Outlet />
      </main>

      <nav
        aria-label="Secciones"
        className="fixed inset-x-0 bottom-0 z-30 border-t border-borde bg-tarjeta/95 pb-[env(safe-area-inset-bottom)] backdrop-blur"
      >
        <ul className="mx-auto flex max-w-2xl">
          {SECCIONES.map((seccion) => (
            <li key={seccion.ruta} className="flex-1">
              <NavLink
                to={seccion.ruta}
                className={({ isActive }) =>
                  `block py-3 text-center text-xs font-medium transition-colors ${
                    isActive ? 'text-acento-texto' : 'text-secundario'
                  }`
                }
              >
                {seccion.nombre}
              </NavLink>
            </li>
          ))}
        </ul>
      </nav>
    </div>
  )
}
