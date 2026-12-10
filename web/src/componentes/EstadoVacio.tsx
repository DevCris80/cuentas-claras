import type { ReactNode } from 'react'

import { cn } from '@/lib/utilidades'

/** Mensaje de estado vacío y, si hace falta, una acción. */
export function EstadoVacio({
  children,
  accion,
  className,
}: {
  children: ReactNode
  accion?: ReactNode
  className?: string
}) {
  return (
    <div
      className={cn(
        'rounded-3xl border border-borde bg-tarjeta px-5 py-4 shadow-suave',
        className,
      )}
    >
      <p className="text-lg leading-snug text-secundario">{children}</p>
      {accion ? <div className="mt-3">{accion}</div> : null}
    </div>
  )
}
