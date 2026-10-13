import { useQuery } from '@tanstack/react-query'
import { useId, useState } from 'react'

import type { components } from '../api/schema'
import { api, pedir } from '../lib/api'
import { formatearCOP } from '../lib/dinero'
import { formatearFecha } from '../lib/fechas'
import { esElMismoPeriodo, esteAnio, esteMes, mesPasado, type Periodo } from '../lib/periodos'

type Resumen = components['schemas']['Resumen']
type TotalDeCategoria = components['schemas']['TotalDeCategoria']

const ATAJOS: { nombre: string; periodo: () => Periodo }[] = [
  { nombre: 'Este mes', periodo: esteMes },
  { nombre: 'Mes pasado', periodo: mesPasado },
  { nombre: 'Este año', periodo: esteAnio },
]

const FECHA = /^\d{4}-\d{2}-\d{2}$/

/** Por qué no se puede pedir el reporte de este período, o `null` si está bien. */
function problemaDe({ desde, hasta }: Periodo): string | null {
  if (!FECHA.test(desde) || !FECHA.test(hasta)) return 'Elige las dos fechas del período.'
  // Con el formato de la API, el orden alfabético es el orden de las fechas.
  if (desde > hasta) return 'La fecha «desde» no puede ser posterior a la fecha «hasta».'
  return null
}

/** Totales de ingresos y gastos de un período y su desglose por `Categoría`. */
export function Reportes() {
  const id = useId()
  const [periodo, setPeriodo] = useState<Periodo>(esteMes)
  const problema = problemaDe(periodo)

  const resumen = useQuery({
    queryKey: ['reportes', periodo.desde, periodo.hasta],
    queryFn: () => pedir(api.GET('/reportes/resumen', { params: { query: periodo } })),
    enabled: problema === null,
    // Las otras pantallas no invalidan esta clave al registrar o editar: el reporte se
    // vuelve a pedir cada vez que se abre la pantalla.
    staleTime: 0,
    refetchOnMount: 'always',
  })

  return (
    <section className="space-y-5">
      <h1 className="text-xl font-bold">Reportes</h1>

      <div className="tarjeta space-y-3">
        <div className="grid grid-cols-3 gap-2" role="group" aria-label="Período">
          {ATAJOS.map((atajo) => {
            const elegido = esElMismoPeriodo(periodo, atajo.periodo())
            return (
              <button
                key={atajo.nombre}
                type="button"
                aria-pressed={elegido}
                className={`rounded-lg border px-2 py-2.5 text-sm font-medium ${
                  elegido
                    ? 'border-teal-700 bg-teal-50 text-teal-800'
                    : 'border-slate-300 bg-white text-slate-700 hover:bg-slate-100'
                }`}
                onClick={() => setPeriodo(atajo.periodo())}
              >
                {atajo.nombre}
              </button>
            )
          })}
        </div>
        <div className="grid grid-cols-2 gap-3">
          <div className="min-w-0">
            <label className="etiqueta" htmlFor={`${id}-desde`}>
              Desde
            </label>
            <input
              id={`${id}-desde`}
              className="campo"
              type="date"
              value={periodo.desde}
              onChange={(e) => setPeriodo({ ...periodo, desde: e.target.value })}
            />
          </div>
          <div className="min-w-0">
            <label className="etiqueta" htmlFor={`${id}-hasta`}>
              Hasta
            </label>
            <input
              id={`${id}-hasta`}
              className="campo"
              type="date"
              value={periodo.hasta}
              onChange={(e) => setPeriodo({ ...periodo, hasta: e.target.value })}
            />
          </div>
        </div>
        {problema && (
          <p className="aviso-error" role="alert">
            {problema}
          </p>
        )}
      </div>

      {resumen.isError && (
        <p className="aviso-error" role="alert">
          {resumen.error.message}
        </p>
      )}
      {!problema && resumen.isPending && <p className="text-slate-500">Cargando…</p>}
      {!problema && resumen.data && <ResumenDelPeriodo resumen={resumen.data} />}
    </section>
  )
}

function ResumenDelPeriodo({ resumen }: { resumen: Resumen }) {
  const balance = Number(resumen.balance)
  const sinMovimientos =
    resumen.gastos_por_categoria.length === 0 && resumen.ingresos_por_categoria.length === 0

  return (
    <>
      <div className="tarjeta space-y-4">
        <p className="text-sm text-slate-500">
          {resumen.desde === resumen.hasta
            ? formatearFecha(resumen.desde)
            : `${formatearFecha(resumen.desde)} – ${formatearFecha(resumen.hasta)}`}
        </p>
        <dl className="grid grid-cols-2 gap-x-3 gap-y-4">
          <div className="col-span-2">
            <dt className="text-sm font-medium text-slate-600">Balance</dt>
            <dd
              className={`text-3xl font-bold break-words tabular-nums ${
                balance < 0 ? 'text-red-700' : balance > 0 ? 'text-emerald-700' : 'text-slate-900'
              }`}
            >
              {formatearCOP(resumen.balance)}
            </dd>
            {!sinMovimientos && (
              <dd className="text-sm text-slate-500">
                {balance < 0
                  ? 'Gastaste más de lo que entró.'
                  : balance > 0
                    ? 'Entró más de lo que gastaste.'
                    : 'Entró lo mismo que gastaste.'}
              </dd>
            )}
          </div>
          <div className="min-w-0">
            <dt className="text-sm font-medium text-slate-600">Ingresos</dt>
            <dd className="text-lg font-semibold break-words text-emerald-700 tabular-nums">
              {formatearCOP(resumen.total_ingresos)}
            </dd>
          </div>
          <div className="min-w-0">
            <dt className="text-sm font-medium text-slate-600">Gastos</dt>
            <dd className="text-lg font-semibold break-words tabular-nums">
              {formatearCOP(resumen.total_gastos)}
            </dd>
          </div>
        </dl>
      </div>

      {sinMovimientos ? (
        <p className="tarjeta text-slate-600">No hay movimientos en este período.</p>
      ) : (
        <>
          <Desglose
            titulo="Gastos por categoría"
            filas={resumen.gastos_por_categoria}
            total={resumen.total_gastos}
            vacio="No hay gastos en este período."
          />
          <Desglose
            titulo="Ingresos por categoría"
            filas={resumen.ingresos_por_categoria}
            total={resumen.total_ingresos}
            vacio="No hay ingresos en este período."
          />
        </>
      )}
    </>
  )
}

/** Qué parte del total es `monto`, como texto: `"42 %"`. */
function porcentaje(monto: string, total: string): string {
  const parte = (Number(monto) / Number(total)) * 100
  if (parte > 0 && parte < 1) return '<1 %'
  return `${Math.round(parte)} %`
}

/** Las `Categoría`s de un tipo, de la que más suma a la que menos (así las manda la API). */
function Desglose(props: {
  titulo: string
  filas: TotalDeCategoria[]
  total: string
  vacio: string
}) {
  const id = useId()
  // La barra de cada fila es proporcional a la de la fila más grande.
  const mayor = Math.max(...props.filas.map((fila) => Number(fila.total)))

  return (
    <section aria-labelledby={id}>
      <h2
        id={id}
        className="mb-2 px-1 text-sm font-semibold tracking-wide text-slate-500 uppercase"
      >
        {props.titulo}
      </h2>
      {props.filas.length === 0 ? (
        <p className="tarjeta text-slate-500">{props.vacio}</p>
      ) : (
        <ul className="tarjeta divide-y divide-slate-100 p-0">
          {props.filas.map((fila) => (
            <li key={fila.categoria_id} className="space-y-1.5 px-4 py-3">
              <div className="flex items-baseline justify-between gap-3">
                <p className="min-w-0 font-medium break-words">{fila.nombre}</p>
                <p className="shrink-0 font-semibold tabular-nums">{formatearCOP(fila.total)}</p>
              </div>
              <div className="flex items-center gap-3">
                <div className="h-2 min-w-0 flex-1 rounded-full bg-slate-100" aria-hidden="true">
                  <div
                    className="h-2 min-w-1 rounded-full bg-teal-600"
                    style={{ width: `${(Number(fila.total) / mayor) * 100}%` }}
                  />
                </div>
                <p className="w-11 shrink-0 text-right text-sm text-slate-500 tabular-nums">
                  {porcentaje(fila.total, props.total)}
                </p>
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}
