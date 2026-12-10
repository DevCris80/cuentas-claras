import { type ReactNode, useId } from 'react'

import type { components } from '../api/schema'
import { formatearCOP } from '../lib/dinero'
import { tonoDe } from '../lib/paleta'
import { EstadoVacio } from './EstadoVacio'
import { IconoDeCategoria } from './Paleta'
import { Card } from './ui/card'

type TotalDeCategoria = components['schemas']['TotalDeCategoria']

/** Qué parte del total es `monto`, como texto: `"42 %"`. */
function porcentaje(monto: string, total: string): string {
  const parte = (Number(monto) / Number(total)) * 100
  if (parte > 0 && parte < 1) return '<1 %'
  return `${Math.round(parte)} %`
}

/** Las `Categoría`s de un tipo, de la que más suma a la que menos (así las manda la API). */
export function Desglose(props: {
  titulo: ReactNode
  tipo: 'gasto' | 'ingreso'
  filas: TotalDeCategoria[]
  total: string
  vacio: string
}) {
  const id = useId()
  // La barra de cada fila es proporcional a la de la fila más grande.
  const mayor = Math.max(...props.filas.map((fila) => Number(fila.total)))
  const colorDeMonto = props.tipo === 'gasto' ? 'text-gasto' : 'text-ingreso'
  const signo = props.tipo === 'gasto' ? '−' : '+'

  return (
    <section aria-labelledby={id}>
      <h2
        id={id}
        className="mb-2 px-1 text-sm font-semibold text-secundario"
      >
        {props.titulo}
      </h2>
      {props.filas.length === 0 ? (
        <EstadoVacio>{props.vacio}</EstadoVacio>
      ) : (
        <Card className="overflow-hidden p-0">
          <ul className="divide-y divide-borde">
            {props.filas.map((fila) => (
              <li key={fila.categoria_id} className="flex gap-3 px-4 py-3">
                <IconoDeCategoria color={fila.color} icono={fila.icono} />
                <div className="min-w-0 flex-1 space-y-1.5">
                  <div className="flex items-baseline justify-between gap-3">
                    <p className="min-w-0 font-medium break-words">{fila.nombre}</p>
                    <p className={`shrink-0 font-semibold tabular-nums ${colorDeMonto}`}>
                      <span aria-hidden="true">{signo} </span>
                      <span className="sr-only">{props.tipo === 'gasto' ? 'Gasto: ' : 'Ingreso: '}</span>
                      {formatearCOP(fila.total)}
                    </p>
                  </div>
                  <div className="flex items-center gap-3">
                    <div className="h-2 min-w-0 flex-1 rounded-full bg-tarjeta-elevada" aria-hidden="true">
                      {/* La barra lleva el color de la categoría, como en el resto de la app. */}
                      <div
                        className="h-2 min-w-1 rounded-full"
                        style={{
                          width: `${(Number(fila.total) / mayor) * 100}%`,
                          backgroundColor: tonoDe(fila.color),
                        }}
                      />
                    </div>
                    <p className="w-11 shrink-0 text-right text-sm text-secundario tabular-nums">
                      {porcentaje(fila.total, props.total)}
                    </p>
                  </div>
                </div>
              </li>
            ))}
          </ul>
        </Card>
      )}
    </section>
  )
}
