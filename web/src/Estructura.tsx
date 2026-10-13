import { useQueryClient } from '@tanstack/react-query'
import { Navigate, NavLink, Outlet } from 'react-router'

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
      <header className="flex items-center justify-between px-4 py-3">
        <span className="text-lg font-bold text-teal-800">Cuentas Claras</span>
        <button className="boton-secundario px-3 py-1.5 text-sm" onClick={cerrarSesion}>
          Cerrar sesión
        </button>
      </header>
      <main className="flex-1 px-4 pb-24">
        <Outlet />
      </main>
      <nav className="fixed inset-x-0 bottom-0 border-t border-slate-200 bg-white pb-[env(safe-area-inset-bottom)]">
        <ul className="mx-auto flex max-w-2xl">
          {SECCIONES.map((seccion) => (
            <li key={seccion.ruta} className="flex-1">
              <NavLink
                to={seccion.ruta}
                className={({ isActive }) =>
                  `block py-3 text-center text-xs font-medium ${
                    isActive ? 'text-teal-700' : 'text-slate-500'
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
