import { useQuery } from '@tanstack/react-query'
import { useId, useState } from 'react'

import type { components } from '../api/schema'
import { api, pedir } from '../lib/api'
import { CLAVES } from '../lib/consultas'
import { proyectarDeuda } from '../lib/deudas'
import { formatearCOP, montoDesdeAPI, montoParaAPI } from '../lib/dinero'
import { ATAJOS } from '../lib/periodos'
import { CampoMonto } from './CampoMonto'
import { Cargando } from './Cargando'
import { Desglose } from './Desglose'
import { Alert, AlertDescription } from './ui/alert'
import { Card } from './ui/card'
import { Label } from './ui/label'
import { ToggleGroup, ToggleGroupItem } from './ui/toggle-group'

type Cuenta = components['schemas']['CuentaConSaldo']

/** En qué `Categoría`s se ha gastado con una `Deuda` en un período. */
export function GastosDeDeuda({ cuentaId }: { cuentaId: string }) {
  const [elegido, setElegido] = useState(ATAJOS[0])
  const periodo = elegido.periodo()
  const resumen = useQuery({
    queryKey: [...CLAVES.reportes, cuentaId, periodo.desde, periodo.hasta],
    queryFn: () =>
      pedir(
        api.GET('/reportes/resumen', { params: { query: { ...periodo, cuenta_id: cuentaId } } }),
      ),
    staleTime: 0,
    refetchOnMount: 'always',
  })

  return (
    <div className="space-y-3">
      <ToggleGroup
        type="single"
        value={elegido.nombre}
        aria-label="Período de los gastos"
        className="grid w-full grid-cols-3"
        onValueChange={(nombre) => {
          const atajo = ATAJOS.find((opcion) => opcion.nombre === nombre)
          if (atajo) setElegido(atajo)
        }}
      >
        {ATAJOS.map((atajo) => (
          <ToggleGroupItem key={atajo.nombre} value={atajo.nombre} className="px-2">
            {atajo.nombre}
          </ToggleGroupItem>
        ))}
      </ToggleGroup>
      {resumen.isError ? (
        <Alert variant="destructivo">
          <AlertDescription>{resumen.error.message}</AlertDescription>
        </Alert>
      ) : resumen.isPending ? (
        <Cargando forma="lista" />
      ) : (
        <Desglose
          titulo={`Gastos por categoría: ${formatearCOP(resumen.data.total_gastos)}`}
          tipo="gasto"
          filas={resumen.data.gastos_por_categoria}
          total={resumen.data.total_gastos}
          vacio="No hay gastos con esta deuda en este período."
        />
      )}
    </div>
  )
}

/** «Si pago tanto al mes, ¿cuándo termino y cuánto pago en intereses?» */
export function CalculadoraDeDeuda({ cuenta }: { cuenta: Cuenta }) {
  const id = useId()
  const cuota = cuenta.deuda?.cuota
  const [pago, setPago] = useState(cuota ? montoDesdeAPI(cuota) : '')
  const debe = -Number(cuenta.saldo)
  if (debe <= 0) return null

  const tasa = cuenta.deuda?.tasa_ea == null ? null : Number(cuenta.deuda.tasa_ea)
  const mensual = Number(montoParaAPI(pago))
  const proyeccion = mensual > 0 ? proyectarDeuda(debe, mensual, tasa) : undefined

  return (
    <Card className="space-y-3 p-5">
      <h2 className="font-semibold">¿Cuándo termino de pagarla?</h2>
      <div>
        <Label htmlFor={id}>Pago mensual (COP)</Label>
        <CampoMonto id={id} valor={pago} onCambiar={setPago} />
      </div>
      <div aria-live="polite">
        {proyeccion === null && (
          <p className="text-sm text-gasto">
            Ese pago no cubre los intereses: así nunca terminas de pagarla.
          </p>
        )}
        {proyeccion && (
          <>
            <p className="font-medium">
              Terminas en {proyeccion.meses} {proyeccion.meses === 1 ? 'mes' : 'meses'}.
            </p>
            <p className="text-sm text-secundario">
              {proyeccion.intereses === null
                ? 'Sin tasa registrada, no se calculan intereses.'
                : `Pagas cerca de ${formatearCOP(Math.round(proyeccion.intereses))} en intereses.`}
            </p>
          </>
        )}
      </div>
    </Card>
  )
}
