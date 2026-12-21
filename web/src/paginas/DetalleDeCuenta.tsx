import { useQuery } from '@tanstack/react-query'
import { ArrowLeft, ArrowLeftRight } from 'lucide-react'
import { Link, useParams } from 'react-router'

import type { components } from '../api/schema'
import { CalculadoraDeDeuda, GastosDeDeuda } from '../componentes/AnalisisDeDeuda'
import { Cargando } from '../componentes/Cargando'
import { CuotaDeManejo } from '../componentes/CuotaDeManejo'
import { EstadoVacio } from '../componentes/EstadoVacio'
import { MontoAnimado } from '../componentes/MontoAnimado'
import { IconoDeCategoria, NombreDeCuenta } from '../componentes/Paleta'
import { Alert, AlertDescription } from '../componentes/ui/alert'
import { Button } from '../componentes/ui/button'
import { Card } from '../componentes/ui/card'
import { api, pedir } from '../lib/api'
import { CLAVES, useCategorias, useCuentas } from '../lib/consultas'
import { condicionesDeDeuda, nombreDeTipoDeDeuda } from '../lib/deudas'
import { esNegativo, formatearCOP } from '../lib/dinero'
import { useRegistro } from '../lib/estructura'
import { formatearFecha, hoy } from '../lib/fechas'
import { EditarCuenta } from './Cuentas'

type Renglon = components['schemas']['Renglon']

/** El saldo de una `Deuda` es negativo cuando se debe; en pantalla se muestra en positivo. */
function deudaEnPositivo(saldo: string): string {
  return saldo.startsWith('-') ? saldo.slice(1) : saldo
}

/** Los `Movimiento`s y `Transferencia`s de una `Cuenta`, para explicar su saldo renglón a renglón. */
export function DetalleDeCuenta() {
  const { cuentaId = '' } = useParams()
  const { abrirDeuda } = useRegistro()
  const ruta = { params: { path: { cuenta_id: cuentaId } } }
  const cuenta = useQuery({
    queryKey: [...CLAVES.cuentas, cuentaId],
    queryFn: () => pedir(api.GET('/cuentas/{cuenta_id}', ruta)),
  })
  const renglones = useQuery({
    queryKey: [...CLAVES.cuentas, cuentaId, 'renglones'],
    queryFn: () => pedir(api.GET('/cuentas/{cuenta_id}/renglones', ruta)),
  })
  // El corte depende del día de hoy y solo lo calcula `/deudas`.
  const deuda = useQuery({
    queryKey: [...CLAVES.cuentas, cuentaId, 'deuda', hoy()],
    queryFn: () =>
      pedir(
        api.GET('/deudas/{cuenta_id}', {
          params: { path: { cuenta_id: cuentaId }, query: { hoy: hoy() } },
        }),
      ),
    enabled: cuenta.data?.tipo === 'deuda',
  })
  const corte = deuda.data?.deuda?.corte
  const cuentas = useCuentas()
  const categorias = useCategorias()

  const error = cuenta.error ?? renglones.error ?? deuda.error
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

  const esDeuda = (cuenta.data ?? cuentas.data?.find((c) => c.id === cuentaId))?.tipo === 'deuda'

  return (
    <section className="space-y-4">
      <Button asChild variant="ghost" size="sm" className="-ml-3">
        <Link to={esDeuda ? '/cuentas/deudas' : '/cuentas'}>
          <ArrowLeft />
          {esDeuda ? 'Deudas' : 'Cuentas'}
        </Link>
      </Button>

      {error && (
        <Alert variant="destructivo">
          <AlertDescription>{error.message}</AlertDescription>
        </Alert>
      )}

      {cuenta.isPending && !error && <Cargando forma="cuenta" />}

      {cuenta.data && (
        <Card className="p-5">
          <div className="flex items-start justify-between gap-3">
            <h1 className="min-w-0 text-xl font-semibold">
              <NombreDeCuenta cuenta={cuenta.data} className="gap-2" punto="size-3" />
            </h1>
            {cuenta.data.tipo === 'deuda' ? (
              <p className="shrink-0 text-right">
                <span className="block text-sm text-secundario">Debes</span>
                <MontoAnimado
                  valor={Number(deudaEnPositivo(cuenta.data.saldo))}
                  className="text-xl font-semibold text-gasto"
                />
              </p>
            ) : (
              <MontoAnimado
                valor={cuenta.data.saldo}
                className={`shrink-0 text-xl font-semibold ${
                  esNegativo(cuenta.data.saldo) ? 'text-gasto' : ''
                }`}
              />
            )}
          </div>
          <p className="mt-1 text-sm text-secundario">
            {cuenta.data.tipo === 'deuda' ? 'Deuda inicial de' : 'Saldo inicial de'}{' '}
            {formatearCOP(
              cuenta.data.tipo === 'deuda'
                ? deudaEnPositivo(cuenta.data.saldo_inicial)
                : cuenta.data.saldo_inicial,
            )}{' '}
            al {formatearFecha(cuenta.data.fecha_saldo_inicial)}
          </p>
          {cuenta.data.tipo === 'deuda' && cuenta.data.deuda && (
            <div className="mt-3 space-y-1 text-sm text-secundario">
              <p>{nombreDeTipoDeDeuda(cuenta.data.deuda.tipo_deuda)}</p>
              {condicionesDeDeuda(cuenta.data.deuda).length > 0 && (
                <p className="break-words">
                  {condicionesDeDeuda(cuenta.data.deuda).join(' · ')}
                </p>
              )}
            </div>
          )}
          {corte && (
            <div className="mt-4 border-t border-borde pt-4">
              <p className="flex flex-wrap items-baseline justify-between gap-x-3">
                <span className="font-medium">A pagar en este corte</span>
                <MontoAnimado valor={corte.a_pagar} className="text-lg font-semibold" />
              </p>
              <p className="text-sm text-secundario">Corte del {formatearFecha(corte.fecha)}</p>
            </div>
          )}
          {deuda.data && corte?.cuota_de_manejo_pendiente && (
            <div className="mt-4 border-t border-borde pt-4">
              <CuotaDeManejo cuenta={deuda.data} />
            </div>
          )}
          <div className="mt-4 flex justify-end gap-2">
            {cuenta.data.tipo === 'deuda' ? (
              <Button size="sm" onClick={() => abrirDeuda({ deudaId: cuentaId, accion: 'abono' })}>
                Registrar pago
              </Button>
            ) : (
              <Button asChild size="sm">
                <Link to={`/transferencias?origen=${cuentaId}`}>Transferir</Link>
              </Button>
            )}
            <EditarCuenta cuenta={cuenta.data} />
          </div>
        </Card>
      )}

      {cuenta.data?.tipo === 'deuda' && (
        // `key`: al pasar a otra deuda, la calculadora y el período empiezan de nuevo.
        <div key={cuentaId} className="space-y-4">
          <GastosDeDeuda cuentaId={cuentaId} />
          <CalculadoraDeDeuda cuenta={cuenta.data} />
        </div>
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
