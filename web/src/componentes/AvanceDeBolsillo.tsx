import { CircleAlert, CircleCheck, TriangleAlert } from 'lucide-react'

import type { components } from '../api/schema'
import { formatearCOP } from '../lib/dinero'
import { cn } from '../lib/utilidades'

/** Cada estado lleva texto e ícono además del color. */
const ESTADOS = {
  bien: { texto: 'Vas bien', Icono: CircleCheck, color: 'text-ingreso', barra: 'bg-ingreso' },
  cerca: { texto: 'Cerca de agotarse', Icono: TriangleAlert, color: 'text-aviso', barra: 'bg-aviso' },
  agotado: { texto: 'Agotado', Icono: CircleAlert, color: 'text-gasto', barra: 'bg-gasto' },
}

/** Disponible, consumido y cupo de un `Ciclo`, con su barra y su estado. */
export function AvanceDeBolsillo({ ciclo }: { ciclo: components['schemas']['CicloLeido'] }) {
  const { texto, Icono, color, barra } = ESTADOS[ciclo.estado]
  // La API cuenta un cupo vacío como agotado; decir «100 %» de nada confundiría.
  const sinCupo = Number(ciclo.cupo) === 0 && Number(ciclo.consumido) === 0
  return (
    <div className="space-y-1.5">
      <p className="tabular-nums">
        <span className="text-lg font-semibold">{formatearCOP(ciclo.disponible)}</span>{' '}
        <span className="text-sm text-secundario">disponible</span>
      </p>
      <p className="text-sm text-secundario tabular-nums">
        Consumido {formatearCOP(ciclo.consumido)} de un cupo de {formatearCOP(ciclo.cupo)}
      </p>
      {/* La barra repite lo que ya dice el texto: se oculta a los lectores de pantalla. */}
      <div aria-hidden="true" className="h-2 overflow-hidden rounded-full bg-hover">
        <div
          className={cn('h-full rounded-full', barra)}
          style={{ width: sinCupo ? 0 : `${Math.min(ciclo.porcentaje, 100)}%` }}
        />
      </div>
      <p className={cn('flex items-center gap-1.5 text-sm font-medium', color)}>
        <Icono className="size-4 shrink-0" aria-hidden="true" />
        {sinCupo ? 'Sin cupo' : `${texto} · ${ciclo.porcentaje} %`}
      </p>
    </div>
  )
}
