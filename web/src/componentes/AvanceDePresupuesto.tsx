import { CircleAlert, CircleCheck, TriangleAlert } from 'lucide-react'

import type { components } from '../api/schema'
import { formatearCOP } from '../lib/dinero'
import { cn } from '../lib/utilidades'

/** Cada estado lleva texto e ícono además del color. */
const ESTADOS = {
  bien: { texto: 'Vas bien', Icono: CircleCheck, color: 'text-ingreso', barra: 'bg-ingreso' },
  cerca: {
    texto: 'Cerca del límite',
    Icono: TriangleAlert,
    color: 'text-aviso',
    barra: 'bg-aviso',
  },
  excedido: { texto: 'Excedido', Icono: CircleAlert, color: 'text-gasto', barra: 'bg-gasto' },
}

/** Lo gastado frente al límite, con su barra y su estado. */
export function AvanceDePresupuesto({ de }: { de: components['schemas']['MesDePresupuesto'] }) {
  const { texto, Icono, color, barra } = ESTADOS[de.estado]
  return (
    <div className="space-y-1.5">
      <p className="text-sm text-secundario tabular-nums">
        {formatearCOP(de.gastado)} de {formatearCOP(de.limite)}
      </p>
      {/* La barra repite lo que ya dice el texto: se oculta a los lectores de pantalla. */}
      <div aria-hidden="true" className="h-2 overflow-hidden rounded-full bg-hover">
        <div
          className={cn('h-full rounded-full', barra)}
          style={{ width: `${Math.min(de.porcentaje, 100)}%` }}
        />
      </div>
      <p className={cn('flex items-center gap-1.5 text-sm font-medium', color)}>
        <Icono className="size-4 shrink-0" aria-hidden="true" />
        {texto} · {de.porcentaje} %
      </p>
    </div>
  )
}
