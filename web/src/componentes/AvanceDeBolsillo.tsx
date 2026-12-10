import { CircleAlert, CircleCheck, TriangleAlert } from 'lucide-react'

import type { components } from '../api/schema'
import { esNegativo, formatearCOP } from '../lib/dinero'
import { cn } from '../lib/utilidades'
import { BarraDeAvance } from './BarraDeAvance'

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
  // Gastado más que el cupo: se dice cuánto, en positivo, en vez de un «disponible» negativo.
  const excedido = esNegativo(ciclo.disponible)
  return (
    <div className="space-y-1.5">
      {excedido ? (
        <p className="tabular-nums">
          <span className="text-sm text-secundario">Te pasaste por</span>{' '}
          <span className="text-lg font-semibold text-gasto">
            {formatearCOP(ciclo.disponible.replace('-', ''))}
          </span>
        </p>
      ) : (
        <p className="tabular-nums">
          <span className="text-lg font-semibold">{formatearCOP(ciclo.disponible)}</span>{' '}
          <span className="text-sm text-secundario">disponible</span>
        </p>
      )}
      <p className="text-sm text-secundario tabular-nums">
        Consumido {formatearCOP(ciclo.consumido)} de un cupo de {formatearCOP(ciclo.cupo)}
      </p>
      <BarraDeAvance porcentaje={sinCupo ? 0 : ciclo.porcentaje} className={barra} />
      <p className={cn('flex items-center gap-1.5 text-sm font-medium', color)}>
        <Icono className="size-4 shrink-0" aria-hidden="true" />
        {sinCupo ? 'Sin cupo' : `${excedido ? 'Excedido' : texto} · ${ciclo.porcentaje} %`}
      </p>
    </div>
  )
}
