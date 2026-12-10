import { useQuery } from '@tanstack/react-query'
import { useId, useState } from 'react'

import type { components } from '../api/schema'
import { Cargando } from '../componentes/Cargando'
import { Desglose } from '../componentes/Desglose'
import { EstadoVacio } from '../componentes/EstadoVacio'
import { MontoAnimado } from '../componentes/MontoAnimado'
import { Alert, AlertDescription } from '../componentes/ui/alert'
import { Card } from '../componentes/ui/card'
import { Input } from '../componentes/ui/input'
import { Label } from '../componentes/ui/label'
import { ToggleGroup, ToggleGroupItem } from '../componentes/ui/toggle-group'
import { api, pedir } from '../lib/api'
import { CLAVES } from '../lib/consultas'
import { formatearFecha } from '../lib/fechas'
import { ATAJOS, esElMismoPeriodo, esteMes, type Periodo } from '../lib/periodos'

type Resumen = components['schemas']['Resumen']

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
  const atajoElegido = ATAJOS.find((atajo) => esElMismoPeriodo(periodo, atajo.periodo()))

  const resumen = useQuery({
    queryKey: [...CLAVES.reportes, periodo.desde, periodo.hasta],
    queryFn: () => pedir(api.GET('/reportes/resumen', { params: { query: periodo } })),
    enabled: problema === null,
    // Las otras pantallas no invalidan esta clave al registrar o editar: el reporte se
    // vuelve a pedir cada vez que se abre la pantalla.
    staleTime: 0,
    refetchOnMount: 'always',
  })

  return (
    <section className="space-y-5">
      <h1 className="text-xl font-semibold">Reportes</h1>

      <Card className="space-y-4 p-5">
        <ToggleGroup
          type="single"
          value={atajoElegido?.nombre ?? ''}
          aria-label="Período"
          className="grid w-full grid-cols-3"
          onValueChange={(nombre) => {
            const atajo = ATAJOS.find((opcion) => opcion.nombre === nombre)
            if (atajo) setPeriodo(atajo.periodo())
          }}
        >
          {ATAJOS.map((atajo) => (
            <ToggleGroupItem key={atajo.nombre} value={atajo.nombre} className="px-2">
              {atajo.nombre}
            </ToggleGroupItem>
          ))}
        </ToggleGroup>
        <div className="grid grid-cols-2 gap-3">
          <div className="min-w-0">
            <Label htmlFor={`${id}-desde`}>Desde</Label>
            <Input
              id={`${id}-desde`}
              type="date"
              value={periodo.desde}
              onChange={(e) => setPeriodo({ ...periodo, desde: e.target.value })}
            />
          </div>
          <div className="min-w-0">
            <Label htmlFor={`${id}-hasta`}>Hasta</Label>
            <Input
              id={`${id}-hasta`}
              type="date"
              value={periodo.hasta}
              onChange={(e) => setPeriodo({ ...periodo, hasta: e.target.value })}
            />
          </div>
        </div>
        {problema && (
          <p className="text-sm text-gasto" role="alert">
            {problema}
          </p>
        )}
      </Card>

      {resumen.isError && (
        <Alert variant="destructivo">
          <AlertDescription>{resumen.error.message}</AlertDescription>
        </Alert>
      )}
      {!problema && resumen.isPending && <Cargando forma="reporte" />}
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
      <Card className="space-y-4 p-5">
        <p className="text-sm text-secundario">
          {resumen.desde === resumen.hasta
            ? formatearFecha(resumen.desde)
            : `${formatearFecha(resumen.desde)} – ${formatearFecha(resumen.hasta)}`}
        </p>
        <dl className="grid grid-cols-2 gap-x-3 gap-y-4">
          <div className="col-span-2">
            <dt className="text-sm font-medium text-secundario">Balance</dt>
            <dd
              className={`text-3xl font-semibold break-words ${
                balance < 0 ? 'text-gasto' : balance > 0 ? 'text-ingreso' : 'text-texto'
              }`}
            >
              {/* El balance negativo ya trae su signo; el positivo lo lleva aparte. */}
              {balance > 0 && <span aria-hidden="true">+ </span>}
              <MontoAnimado valor={resumen.balance} />
            </dd>
            {!sinMovimientos && (
              <dd className="text-sm text-secundario">
                {balance < 0
                  ? 'Gastaste más de lo que entró.'
                  : balance > 0
                    ? 'Entró más de lo que gastaste.'
                    : 'Entró lo mismo que gastaste.'}
              </dd>
            )}
          </div>
          <div className="min-w-0">
            <dt className="text-sm font-medium text-secundario">Ingresos</dt>
            <dd className="text-lg font-semibold break-words text-ingreso">
              <span aria-hidden="true">+ </span>
              <span className="sr-only">Ingresos: </span>
              <MontoAnimado valor={resumen.total_ingresos} />
            </dd>
          </div>
          <div className="min-w-0">
            <dt className="text-sm font-medium text-secundario">Gastos</dt>
            <dd className="text-lg font-semibold break-words text-gasto">
              <span aria-hidden="true">− </span>
              <span className="sr-only">Gastos: </span>
              <MontoAnimado valor={resumen.total_gastos} />
            </dd>
          </div>
        </dl>
      </Card>

      {sinMovimientos ? (
        <EstadoVacio>No hay movimientos en este período.</EstadoVacio>
      ) : (
        <>
          <Desglose
            titulo="Gastos por categoría"
            tipo="gasto"
            filas={resumen.gastos_por_categoria}
            total={resumen.total_gastos}
            vacio="No hay gastos en este período."
          />
          <Desglose
            titulo="Ingresos por categoría"
            tipo="ingreso"
            filas={resumen.ingresos_por_categoria}
            total={resumen.total_ingresos}
            vacio="No hay ingresos en este período."
          />
        </>
      )}
    </>
  )
}
