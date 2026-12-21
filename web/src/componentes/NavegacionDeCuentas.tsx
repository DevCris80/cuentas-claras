import { NavLink } from 'react-router'

import { cn } from '../lib/utilidades'

const ENLACES = [
  { ruta: '/cuentas', nombre: 'Cuentas', exacto: true },
  { ruta: '/cuentas/deudas', nombre: 'Deudas', exacto: false },
] as const

/** Navegación entre las dos pestañas de Cuentas: el dinero y las `Deuda`s. */
export function NavegacionDeCuentas() {
  return (
    <nav
      aria-label="Cuentas"
      className="inline-flex items-center gap-1 rounded-full border border-borde bg-tarjeta p-1 shadow-suave"
    >
      {ENLACES.map(({ ruta, nombre, exacto }) => (
        <NavLink
          key={ruta}
          to={ruta}
          end={exacto}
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
