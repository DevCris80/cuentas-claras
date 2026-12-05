import type { ReactNode } from 'react'

import { cn } from '@/lib/utilidades'

/** Mensaje de estado vacío con el acento manuscrito de Reenie Beanie y, si hace falta, una acción. */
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
      <p className="font-acento text-2xl leading-snug text-secundario">{children}</p>
      {accion ? <div className="mt-3">{accion}</div> : null}
    </div>
  )
}
