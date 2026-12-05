import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { type FormEvent, useId, useState } from 'react'
import { Link } from 'react-router'

import type { components } from '../api/schema'
import { CampoMonto } from '../componentes/CampoMonto'
import { api, pedir } from '../lib/api'
import { formatearCOP, montoDesdeAPI, montoParaAPI } from '../lib/dinero'
import { formatearFecha, hoy } from '../lib/fechas'

type Cuenta = components['schemas']['CuentaConSaldo']
type Transferencia = components['schemas']['TransferenciaLeida']

const CLAVE = ['transferencias']
const CLAVE_DE_CUENTAS = ['cuentas']

/** Una Transferencia cambia el saldo de dos Cuentas: tras guardar se vuelven a pedir ambas listas. */
function useRefrescar() {
  const consultas = useQueryClient()
  return () =>
    Promise.all([
      consultas.invalidateQueries({ queryKey: CLAVE }),
      consultas.invalidateQueries({ queryKey: CLAVE_DE_CUENTAS }),
    ])
}

export function Transferencias() {
  const refrescar = useRefrescar()
  // Cambia tras cada alta, para que el formulario vuelva a empezar en blanco.
  const [altas, setAltas] = useState(0)
  const cuentas = useQuery({
    queryKey: CLAVE_DE_CUENTAS,
    queryFn: () => pedir(api.GET('/cuentas')),
  })
  const transferencias = useQuery({
    queryKey: CLAVE,
    queryFn: () => pedir(api.GET('/transferencias')),
  })

  const crear = useMutation({
    mutationFn: (valores: ValoresDeTransferencia) =>
      pedir(api.POST('/transferencias', { body: valores })),
    onSuccess: async () => {
      await refrescar()
      setAltas((n) => n + 1)
    },
  })

  const error = cuentas.error ?? transferencias.error

  return (
    <section className="space-y-5">
      <h1 className="text-xl font-bold">Transferencias</h1>

      {(cuentas.isPending || transferencias.isPending) && !error && (
        <p className="text-slate-500">Cargando…</p>
      )}
      {error && (
        <p className="aviso-error" role="alert">
          {error.message}
        </p>
      )}

      {cuentas.data && cuentas.data.length < 2 && (
        <p className="tarjeta text-slate-600">
          Una transferencia mueve plata entre dos de tus cuentas, y{' '}
          {cuentas.data.length === 0 ? 'aún no tienes ninguna' : 'solo tienes una'}.{' '}
          <Link className="font-medium text-teal-700 underline" to="/cuentas">
            Crea tus cuentas
          </Link>{' '}
          para poder registrar la primera.
        </p>
      )}

      {cuentas.data && cuentas.data.length >= 2 && (
        <div className="tarjeta">
          <h2 className="mb-3 font-semibold">Nueva transferencia</h2>
          <FormularioDeTransferencia
            key={altas}
            cuentas={cuentas.data}
            inicial={{
              cuenta_origen_id: cuentas.data[0].id,
              cuenta_destino_id: cuentas.data[1].id,
              monto: '',
              fecha: hoy(),
              descripcion: '',
            }}
            conAyuda
            textoDeGuardar="Registrar transferencia"
            enviando={crear.isPending}
            error={crear.error?.message}
            onGuardar={crear.mutate}
          />
        </div>
      )}

      {cuentas.data && cuentas.data.length >= 2 && transferencias.data?.length === 0 && (
        <p className="tarjeta text-slate-500">Aún no has registrado transferencias.</p>
      )}
      {cuentas.data && transferencias.data && transferencias.data.length > 0 && (
        <ul className="tarjeta divide-y divide-slate-100 p-0">
          {transferencias.data.map((transferencia) => (
            <FilaDeTransferencia
              key={transferencia.id}
              transferencia={transferencia}
              cuentas={cuentas.data}
            />
          ))}
        </ul>
      )}
    </section>
  )
}

function FilaDeTransferencia(props: { transferencia: Transferencia; cuentas: Cuenta[] }) {
  const { transferencia, cuentas } = props
  const refrescar = useRefrescar()
  const [modo, setModo] = useState<'ver' | 'editar' | 'eliminar'>('ver')
  const ruta = { params: { path: { transferencia_id: transferencia.id } } }

  const editar = useMutation({
    mutationFn: (valores: ValoresDeTransferencia) =>
      pedir(api.PATCH('/transferencias/{transferencia_id}', { ...ruta, body: valores })),
    onSuccess: async () => {
      await refrescar()
      setModo('ver')
    },
  })
  const eliminar = useMutation({
    mutationFn: () => pedir(api.DELETE('/transferencias/{transferencia_id}', ruta)),
    onSuccess: refrescar,
  })

  function volver() {
    editar.reset()
    eliminar.reset()
    setModo('ver')
  }

  const nombreDe = (id: string) => cuentas.find((cuenta) => cuenta.id === id)?.nombre ?? '—'
  const origen = nombreDe(transferencia.cuenta_origen_id)
  const destino = nombreDe(transferencia.cuenta_destino_id)

  if (modo === 'editar') {
    return (
      <li className="p-4">
        <h2 className="mb-3 font-semibold">Editar transferencia</h2>
        <FormularioDeTransferencia
          cuentas={cuentas}
          inicial={{
            cuenta_origen_id: transferencia.cuenta_origen_id,
            cuenta_destino_id: transferencia.cuenta_destino_id,
            monto: montoDesdeAPI(transferencia.monto),
            fecha: transferencia.fecha,
            descripcion: transferencia.descripcion,
          }}
          textoDeGuardar="Guardar"
          enviando={editar.isPending}
          error={editar.error?.message}
          onGuardar={editar.mutate}
          onCancelar={volver}
        />
      </li>
    )
  }

  return (
    <li className="space-y-2 p-4">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="font-medium break-words">
            {origen} <span aria-hidden="true">→</span>
            <span className="sr-only">a</span> {destino}
          </p>
          <p className="text-sm text-slate-500">{formatearFecha(transferencia.fecha)}</p>
        </div>
        <p className="shrink-0 font-semibold tabular-nums">{formatearCOP(transferencia.monto)}</p>
      </div>
      {transferencia.descripcion && (
        <p className="text-sm break-words text-slate-600">{transferencia.descripcion}</p>
      )}

      {modo === 'ver' && (
        <div className="flex justify-end gap-2">
          <button className="boton-peligro" onClick={() => setModo('eliminar')}>
            Eliminar
          </button>
          <button className="boton-secundario px-3 py-2 text-sm" onClick={() => setModo('editar')}>
            Editar
          </button>
        </div>
      )}

      {modo === 'eliminar' && (
        <div className="space-y-3 border-t border-slate-200 pt-3">
          <p className="text-sm">
            ¿Eliminar esta transferencia de <strong>{formatearCOP(transferencia.monto)}</strong> de{' '}
            {origen} a {destino}? No se puede deshacer.
          </p>
          {eliminar.isError && (
            <p className="aviso-error" role="alert">
              {eliminar.error.message}
            </p>
          )}
          <div className="flex justify-end gap-2">
            <button
              className="boton-secundario px-3 py-2 text-sm"
              onClick={volver}
              disabled={eliminar.isPending}
            >
              Cancelar
            </button>
            <button
              className="boton-peligro bg-red-50"
              onClick={() => eliminar.mutate()}
              disabled={eliminar.isPending}
            >
              {eliminar.isPending ? 'Eliminando…' : 'Sí, eliminar'}
            </button>
          </div>
        </div>
      )}
    </li>
  )
}

interface ValoresDeTransferencia {
  cuenta_origen_id: string
  cuenta_destino_id: string
  monto: string
  fecha: string
  descripcion: string
}

/** Formulario compartido por registrar y editar. */
function FormularioDeTransferencia(props: {
  cuentas: Cuenta[]
  inicial: ValoresDeTransferencia
  conAyuda?: boolean
  textoDeGuardar: string
  enviando: boolean
  error?: string
  onGuardar: (valores: ValoresDeTransferencia) => void
  onCancelar?: () => void
}) {
  const id = useId()
  const [valores, setValores] = useState(props.inicial)
  const [faltaMonto, setFaltaMonto] = useState(false)

  function cambiar(cambios: Partial<ValoresDeTransferencia>) {
    setValores({ ...valores, ...cambios })
  }

  function cambiarOrigen(origen: string) {
    // Origen y destino no pueden ser la misma Cuenta: elegir como origen la que era
    // destino las intercambia.
    const destino =
      origen === valores.cuenta_destino_id ? valores.cuenta_origen_id : valores.cuenta_destino_id
    cambiar({ cuenta_origen_id: origen, cuenta_destino_id: destino })
  }

  function guardar(evento: FormEvent) {
    evento.preventDefault()
    const monto = montoParaAPI(valores.monto)
    if (monto === '' || Number(monto) <= 0) {
      setFaltaMonto(true)
      return
    }
    props.onGuardar({
      ...valores,
      monto,
      descripcion: valores.descripcion.trim(),
    })
  }

  return (
    <form onSubmit={guardar} className="space-y-4">
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <div>
          <label className="etiqueta" htmlFor={`${id}-origen`}>
            Cuenta origen
          </label>
          <select
            id={`${id}-origen`}
            className="campo"
            value={valores.cuenta_origen_id}
            onChange={(e) => cambiarOrigen(e.target.value)}
          >
            {props.cuentas.map((cuenta) => (
              <option key={cuenta.id} value={cuenta.id}>
                {cuenta.nombre}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="etiqueta" htmlFor={`${id}-destino`}>
            Cuenta destino
          </label>
          <select
            id={`${id}-destino`}
            className="campo"
            value={valores.cuenta_destino_id}
            onChange={(e) => cambiar({ cuenta_destino_id: e.target.value })}
          >
            {props.cuentas
              .filter((cuenta) => cuenta.id !== valores.cuenta_origen_id)
              .map((cuenta) => (
                <option key={cuenta.id} value={cuenta.id}>
                  {cuenta.nombre}
                </option>
              ))}
          </select>
        </div>
      </div>
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <div>
          <label className="etiqueta" htmlFor={`${id}-monto`}>
            Monto (COP)
          </label>
          <CampoMonto
            id={`${id}-monto`}
            valor={valores.monto}
            onCambiar={(monto) => {
              cambiar({ monto })
              setFaltaMonto(false)
            }}
            placeholder="200.000"
            required
          />
          {faltaMonto && (
            <p className="mt-2 text-sm text-red-700" role="alert">
              Escribe un monto mayor que cero.
            </p>
          )}
        </div>
        <div>
          <label className="etiqueta" htmlFor={`${id}-fecha`}>
            Fecha
          </label>
          <input
            id={`${id}-fecha`}
            className="campo"
            type="date"
            required
            value={valores.fecha}
            onChange={(e) => cambiar({ fecha: e.target.value })}
          />
        </div>
      </div>
      <div>
        <label className="etiqueta" htmlFor={`${id}-descripcion`}>
          Descripción <span className="font-normal text-slate-500">(opcional)</span>
        </label>
        <input
          id={`${id}-descripcion`}
          className="campo"
          type="text"
          placeholder="Retiro de cajero"
          maxLength={200}
          value={valores.descripcion}
          onChange={(e) => cambiar({ descripcion: e.target.value })}
        />
      </div>
      {props.conAyuda && (
        <p className="text-sm text-slate-500">
          Una transferencia mueve plata entre dos de tus cuentas sin contar como ingreso ni como
          gasto. Por ejemplo, un retiro de cajero: Lulo Bank → efectivo.
        </p>
      )}
      {props.error && (
        <p className="aviso-error" role="alert">
          {props.error}
        </p>
      )}
      <div className="flex justify-end gap-2">
        {props.onCancelar && (
          <button
            className="boton-secundario"
            type="button"
            onClick={props.onCancelar}
            disabled={props.enviando}
          >
            Cancelar
          </button>
        )}
        <button className="boton" type="submit" disabled={props.enviando}>
          {props.enviando ? 'Guardando…' : props.textoDeGuardar}
        </button>
      </div>
    </form>
  )
}
