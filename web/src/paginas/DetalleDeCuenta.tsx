import { useQuery } from '@tanstack/react-query'
import { Link, useParams } from 'react-router'

import type { components } from '../api/schema'
import { api, pedir } from '../lib/api'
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
  const cuentas = useQuery({ queryKey: ['cuentas'], queryFn: () => pedir(api.GET('/cuentas')) })
  const categorias = useQuery({
    queryKey: ['categorias'],
    queryFn: () => pedir(api.GET('/categorias')),
  })

  const error = cuenta.error ?? renglones.error
  const nombreDeCuenta = (id: string | null) =>
    cuentas.data?.find((c) => c.id === id)?.nombre ?? 'otra cuenta'
  const nombreDeCategoria = (id: string | null) =>
    categorias.data?.find((c) => c.id === id)?.nombre ?? ''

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
      <Link className="text-sm font-medium text-teal-700" to="/cuentas">
        ← Cuentas
      </Link>

      {error && (
        <p className="aviso-error" role="alert">
          {error.message}
        </p>
      )}

      {cuenta.data && (
        <div className="tarjeta">
          <div className="flex items-start justify-between gap-3">
            <h1 className="min-w-0 text-xl font-bold break-words">{cuenta.data.nombre}</h1>
            <p
              className={`shrink-0 text-xl font-bold tabular-nums ${
                esNegativo(cuenta.data.saldo) ? 'text-red-700' : 'text-slate-900'
              }`}
            >
              {formatearCOP(cuenta.data.saldo)}
            </p>
          </div>
          <p className="mt-1 text-sm text-slate-600">
            Saldo inicial de {formatearCOP(cuenta.data.saldo_inicial)} al{' '}
            {formatearFecha(cuenta.data.fecha_saldo_inicial)}
          </p>
        </div>
      )}

      {renglones.isPending && !error && <p className="text-slate-500">Cargando…</p>}

      {renglones.data?.length === 0 && (
        <p className="tarjeta text-slate-600">
          Esta cuenta aún no tiene movimientos ni transferencias.
        </p>
      )}

      {renglones.data && renglones.data.length > 0 && (
        <ul className="tarjeta divide-y divide-slate-100 p-0">
          {renglones.data.map((renglon) => (
            <li
              key={`${renglon.clase}-${renglon.id}`}
              className={`px-4 py-3 ${renglon.afecta_saldo ? '' : 'opacity-60'}`}
            >
              <div className="flex items-baseline justify-between gap-3">
                <p className="min-w-0 font-medium break-words">{titulo(renglon)}</p>
                <p
                  className={`shrink-0 font-semibold tabular-nums ${
                    esNegativo(renglon.monto) ? '' : 'text-emerald-700'
                  }`}
                >
                  {formatearCOP(renglon.monto)}
                </p>
              </div>
              <p className="text-sm break-words text-slate-500">{detalle(renglon)}</p>
              {!renglon.afecta_saldo && (
                <p className="text-sm text-slate-500">
                  Anterior a la fecha de corte: no cambia el saldo.
                </p>
              )}
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}
