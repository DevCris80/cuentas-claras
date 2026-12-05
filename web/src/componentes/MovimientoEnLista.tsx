import type { ReactNode } from 'react'

import type { components } from '@/api/schema'
import { formatearCOP } from '@/lib/dinero'
import { formatearFecha } from '@/lib/fechas'
import { IconoDeCategoria, NombreDeCuenta } from './Paleta'

type Movimiento = components['schemas']['MovimientoLeido']
type Cuenta = components['schemas']['CuentaConSaldo']
type Categoria = components['schemas']['CategoriaLeida']

/**
 * Un `Movimiento` como fila de una lista: ícono de su `Categoría`, descripción, monto con
 * signo y, debajo, fecha, categoría y `Cuenta`. Lo usan Movimientos (con `acciones`) y el
 * inicio. Lo que va abierto encima (editar, confirmar) se pasa en `children`.
 */
export function MovimientoEnLista(props: {
  movimiento: Movimiento
  categoria?: Categoria
  cuenta?: Cuenta
  acciones?: ReactNode
  children?: ReactNode
}) {
  const { movimiento, categoria, cuenta } = props
  const esIngreso = movimiento.tipo === 'ingreso'
  const nombreDeCategoria = categoria?.nombre ?? ''

  return (
    <li className="flex gap-3 py-3 pr-4 pl-3">
      {categoria && (
        <IconoDeCategoria color={categoria.color} icono={categoria.icono} className="mt-0.5" />
      )}
      <div className="min-w-0 flex-1">
        <div className="flex items-baseline justify-between gap-3">
          <p className="min-w-0 font-medium break-words">
            {movimiento.descripcion || nombreDeCategoria}
          </p>
          <p
            className={`shrink-0 font-semibold tabular-nums ${
              esIngreso ? 'text-ingreso' : 'text-gasto'
            }`}
          >
            <span aria-hidden="true">{esIngreso ? '+ ' : '− '}</span>
            <span className="sr-only">{esIngreso ? 'Ingreso: ' : 'Gasto: '}</span>
            {formatearCOP(movimiento.monto)}
          </p>
        </div>
        <div className="flex flex-wrap items-center justify-between gap-x-2">
          <p className="min-w-0 text-sm break-words text-secundario">
            {formatearFecha(movimiento.fecha)}
            {movimiento.descripcion && ` · ${nombreDeCategoria}`}
            {cuenta && (
              <>
                {' · '}
                <NombreDeCuenta cuenta={cuenta} className="gap-1" punto="size-2" />
              </>
            )}
          </p>
          {props.acciones && <div className="-mr-2 ml-auto flex shrink-0">{props.acciones}</div>}
        </div>
      </div>
      {props.children}
    </li>
  )
}
