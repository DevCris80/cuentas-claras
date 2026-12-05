import { useQuery } from '@tanstack/react-query'
import { ArrowLeft, ArrowLeftRight } from 'lucide-react'
import { Link, useParams } from 'react-router'

import type { components } from '../api/schema'
import { Cargando } from '../componentes/Cargando'
import { EstadoVacio } from '../componentes/EstadoVacio'
import { MontoAnimado } from '../componentes/MontoAnimado'
import { IconoDeCategoria, PuntoDeColor } from '../componentes/Paleta'
import { Alert, AlertDescription } from '../componentes/ui/alert'
import { Button } from '../componentes/ui/button'
import { Card } from '../componentes/ui/card'
import { Skeleton } from '../componentes/ui/skeleton'
import { api, pedir } from '../lib/api'
import { useCategorias, useCuentas } from '../lib/consultas'
import { esNegativo, formatearCOP } from '../lib/dinero'
import { formatearFecha } from '../lib/fechas'

type Renglon = components['schemas']['Renglon']

/** Los `Movimiento`s y `Transferencia`s de una `Cuenta`, para explicar su saldo renglón a renglón. */
export function DetalleDeCuenta() {
  const { cuentaId = '' } = useParams()
  const ruta = { params: { path: { cuenta_id: cuentaId } } }
  const cuenta = useQuery({
    queryKey: ['cuentas', cuentaId],
    queryFn: () => pedir(api.GET('/cuentas/{cuenta_id}', ruta)),
  })
  const renglones = useQuery({
    queryKey: ['cuentas', cuentaId, 'renglones'],
    queryFn: () => pedir(api.GET('/cuentas/{cuenta_id}/renglones', ruta)),
  })
  const cuentas = useCuentas()
  const categorias = useCategorias()

  const error = cuenta.error ?? renglones.error
  const nombreDeCuenta = (id: string | null) =>
    cuentas.data?.find((c) => c.id === id)?.nombre ?? 'otra cuenta'
  const categoriaDe = (id: string | null) => categorias.data?.find((c) => c.id === id)
  const nombreDeCategoria = (id: string | null) => categoriaDe(id)?.nombre ?? ''

  function titulo(renglon: Renglon): string {
    if (renglon.clase === 'transferencia') {
      const otra = nombreDeCuenta(renglon.otra_cuenta_id)
      return esNegativo(renglon.monto) ? `Transferencia a ${otra}` : `Transferencia desde ${otra}`
    }
    return renglon.descripcion || nombreDeCategoria(renglon.categoria_id)
  }

  function detalle(renglon: Renglon): string {
    const partes = [formatearFecha(renglon.fecha)]
    if (renglon.descripcion) {
      partes.push(
        renglon.clase === 'transferencia'
          ? renglon.descripcion
          : nombreDeCategoria(renglon.categoria_id),
      )
    }
    return partes.filter(Boolean).join(' · ')
  }

  return (
    <section className="space-y-4">
      <Button asChild variant="ghost" size="sm" className="-ml-3">
        <Link to="/cuentas">
          <ArrowLeft />
          Cuentas
        </Link>
      </Button>

      {error && (
        <Alert variant="destructivo">
          <AlertDescription>{error.message}</AlertDescription>
        </Alert>
      )}

      {cuenta.isPending && !error && (
        <Card className="animate-asomar space-y-3 p-5" aria-hidden="true">
          <div className="flex items-start justify-between gap-3">
            <Skeleton className="h-6 w-2/5" />
            <Skeleton className="h-6 w-28" />
          </div>
          <Skeleton className="h-3 w-3/5" />
        </Card>
      )}

      {cuenta.data && (
        <Card className="p-5">
          <div className="flex items-start justify-between gap-3">
            <h1 className="flex min-w-0 items-center gap-2 text-xl font-semibold break-words">
              <PuntoDeColor color={cuenta.data.color} className="size-3" />
              {cuenta.data.nombre}
            </h1>
            <MontoAnimado
              valor={cuenta.data.saldo}
              className={`shrink-0 text-xl font-semibold ${
                esNegativo(cuenta.data.saldo) ? 'text-gasto' : ''
              }`}
            />
          </div>
          <p className="mt-1 text-sm text-secundario">
            Saldo inicial de {formatearCOP(cuenta.data.saldo_inicial)} al{' '}
            {formatearFecha(cuenta.data.fecha_saldo_inicial)}
          </p>
        </Card>
      )}

      {renglones.isPending && !error && <Cargando forma="lista" />}

      {renglones.data?.length === 0 && (
        <EstadoVacio>Esta cuenta aún no tiene movimientos ni transferencias.</EstadoVacio>
      )}

      {renglones.data && renglones.data.length > 0 && (
        <Card className="overflow-hidden p-0">
          <ul className="divide-y divide-borde">
            {renglones.data.map((renglon) => {
              const entra = !esNegativo(renglon.monto)
              const categoria = categoriaDe(renglon.categoria_id)
              return (
                <li
                  key={`${renglon.clase}-${renglon.id}`}
                  className="flex gap-3 px-4 py-3"
                >
                  {categoria ? (
                    <IconoDeCategoria color={categoria.color} icono={categoria.icono} />
                  ) : (
                    <span
                      aria-hidden="true"
                      className="inline-flex size-9 shrink-0 items-center justify-center rounded-full bg-tarjeta-elevada text-secundario"
                    >
                      <ArrowLeftRight className="size-[1.125rem]" />
                    </span>
                  )}
                  <div className="min-w-0 flex-1">
                    <div className="flex items-baseline justify-between gap-3">
                      <p className="min-w-0 font-medium break-words">{titulo(renglon)}</p>
                      <p
                        className={`shrink-0 font-semibold ${
                          // Lo que no cambia el saldo va apagado, sin perder contraste.
                          !renglon.afecta_saldo ? 'text-secundario' : entra ? 'text-ingreso' : 'text-gasto'
                        }`}
                      >
                        <span aria-hidden="true">{entra ? '+ ' : '− '}</span>
                        <span className="sr-only">{entra ? 'Entra' : 'Sale'}</span>
                        <MontoAnimado valor={Math.abs(Number(renglon.monto))} />
                      </p>
                    </div>
                    <p className="text-sm break-words text-secundario">{detalle(renglon)}</p>
                    {!renglon.afecta_saldo && (
                      <p className="text-sm text-secundario">
                        Anterior a la fecha de corte: no cambia el saldo.
                      </p>
                    )}
                  </div>
                </li>
              )
            })}
          </ul>
        </Card>
      )}
    </section>
  )
}
