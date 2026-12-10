import { NavLink } from 'react-router'

import { cn } from '../lib/utilidades'

const ENLACES = [
  { ruta: '/planear', nombre: 'Presupuestos', end: true },
  { ruta: '/planear/metas', nombre: 'Metas', end: false },
  { ruta: '/planear/bolsillos', nombre: 'Bolsillos', end: false },
] as const

/** Navegación entre las pantallas de Planear: Presupuestos, Metas y Bolsillos. */
export function NavegacionDePlanear() {
  return (
    <nav
      aria-label="Planear"
      className="inline-flex items-center gap-1 rounded-full border border-borde bg-tarjeta p-1 shadow-suave"
    >
      {ENLACES.map(({ ruta, nombre, end }) => (
        <NavLink
          key={ruta}
          to={ruta}
          end={end}
          className={({ isActive }) =>
            cn(
              'rounded-full px-4 py-1.5 text-sm transition-colors',
              'outline-none focus-visible:ring-2 focus-visible:ring-acento/50',
              isActive
                ? 'bg-hover font-semibold text-texto'
                : 'font-medium text-secundario hover:bg-hover hover:text-texto',
            )
          }
        >
          {nombre}
        </NavLink>
      ))}
    </nav>
  )
}
