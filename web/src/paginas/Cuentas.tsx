import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { type FormEvent, useId, useState } from 'react'
import { Link } from 'react-router'

import type { components } from '../api/schema'
import { api, pedir } from '../lib/api'
import { esNegativo, formatearCOP, MONTO_MAXIMO, montoParaCampo } from '../lib/dinero'
import { formatearFecha, hoy } from '../lib/fechas'

type Cuenta = components['schemas']['CuentaConSaldo']
type TipoDeCuenta = components['schemas']['TipoDeCuenta']

const TIPOS: Record<TipoDeCuenta, string> = { digital: 'Digital', efectivo: 'Efectivo' }

const CLAVE = ['cuentas']

export function Cuentas() {
  const consultas = useQueryClient()
  const [creando, setCreando] = useState(false)
  const cuentas = useQuery({ queryKey: CLAVE, queryFn: () => pedir(api.GET('/cuentas')) })

  const crear = useMutation({
    mutationFn: (valores: ValoresDeCuenta) => pedir(api.POST('/cuentas', { body: valores })),
    onSuccess: async () => {
      await consultas.invalidateQueries({ queryKey: CLAVE })
      setCreando(false)
    },
  })

  function alternarFormulario() {
    crear.reset()
    setCreando(!creando)
  }

  return (
    <section className="space-y-4">
      <div className="flex items-center justify-between gap-3">
        <h1 className="text-xl font-bold">Cuentas</h1>
        {!creando && (
          <button className="boton px-3 py-2 text-sm" onClick={alternarFormulario}>
            Nueva cuenta
          </button>
        )}
      </div>

      {creando && (
        <div className="tarjeta">
          <h2 className="mb-3 font-semibold">Nueva cuenta</h2>
          <FormularioDeCuenta
            inicial={{ nombre: '', tipo: 'digital', saldo_inicial: '', fecha_saldo_inicial: hoy() }}
            conTipo
            textoDeGuardar="Crear cuenta"
            enviando={crear.isPending}
            error={crear.error?.message}
            onGuardar={crear.mutate}
            onCancelar={alternarFormulario}
          />
        </div>
      )}

      {cuentas.isPending && <p className="text-slate-500">Cargando…</p>}
      {cuentas.isError && (
        <p className="aviso-error" role="alert">
          {cuentas.error.message}
        </p>
      )}
      {cuentas.data?.length === 0 && !creando && (
        <p className="tarjeta text-slate-600">
          Aún no tienes cuentas. Crea la primera con el dinero que tienes hoy.
        </p>
      )}
      {cuentas.data && cuentas.data.length > 0 && (
        <ul className="space-y-3">
          {cuentas.data.map((cuenta) => (
            <li key={cuenta.id}>
              <TarjetaDeCuenta cuenta={cuenta} />
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}

function TarjetaDeCuenta({ cuenta }: { cuenta: Cuenta }) {
  const consultas = useQueryClient()
  const [modo, setModo] = useState<'ver' | 'editar' | 'eliminar'>('ver')

  const editar = useMutation({
    mutationFn: ({ nombre, saldo_inicial, fecha_saldo_inicial }: ValoresDeCuenta) =>
      pedir(
        api.PATCH('/cuentas/{cuenta_id}', {
          params: { path: { cuenta_id: cuenta.id } },
          body: { nombre, saldo_inicial, fecha_saldo_inicial },
        }),
      ),
    onSuccess: async () => {
      await consultas.invalidateQueries({ queryKey: CLAVE })
      setModo('ver')
    },
  })

  const eliminar = useMutation({
    mutationFn: () =>
      pedir(api.DELETE('/cuentas/{cuenta_id}', { params: { path: { cuenta_id: cuenta.id } } })),
    onSuccess: () => consultas.invalidateQueries({ queryKey: CLAVE }),
  })

  function volver() {
    editar.reset()
    eliminar.reset()
    setModo('ver')
  }

  if (modo === 'editar') {
    return (
      <div className="tarjeta">
        <h2 className="mb-3 font-semibold">Editar cuenta</h2>
        <FormularioDeCuenta
          inicial={{
            nombre: cuenta.nombre,
            tipo: cuenta.tipo,
            saldo_inicial: montoParaCampo(cuenta.saldo_inicial),
            fecha_saldo_inicial: cuenta.fecha_saldo_inicial,
          }}
          textoDeGuardar="Guardar"
          enviando={editar.isPending}
          error={editar.error?.message}
          onGuardar={editar.mutate}
          onCancelar={volver}
        />
      </div>
    )
  }

  return (
    <article className="tarjeta space-y-3">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <h2 className="font-semibold break-words">{cuenta.nombre}</h2>
          <p className="text-sm text-slate-500">{TIPOS[cuenta.tipo]}</p>
        </div>
        <p
          className={`shrink-0 text-lg font-bold tabular-nums ${
            esNegativo(cuenta.saldo) ? 'text-red-700' : 'text-slate-900'
          }`}
        >
          {formatearCOP(cuenta.saldo)}
        </p>
      </div>
      <p className="text-sm text-slate-600">
        Saldo inicial de {formatearCOP(cuenta.saldo_inicial)} al{' '}
        {formatearFecha(cuenta.fecha_saldo_inicial)}
      </p>

      {modo === 'ver' && (
        <div className="flex justify-end gap-2">
          <button className="boton-peligro" onClick={() => setModo('eliminar')}>
            Eliminar
          </button>
          <Link className="boton-secundario px-3 py-2 text-sm" to={`/cuentas/${cuenta.id}`}>
            Ver detalle
          </Link>
          <button className="boton-secundario px-3 py-2 text-sm" onClick={() => setModo('editar')}>
            Editar
          </button>
        </div>
      )}

      {modo === 'eliminar' && (
        <div className="space-y-3 border-t border-slate-200 pt-3">
          <p className="text-sm">
            ¿Eliminar la cuenta <strong>{cuenta.nombre}</strong>? No se puede deshacer.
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
    </article>
  )
}

interface ValoresDeCuenta {
  nombre: string
  tipo: TipoDeCuenta
  saldo_inicial: string
  fecha_saldo_inicial: string
}

/** Formulario compartido por crear y editar. El `tipo` solo se elige al crear. */
function FormularioDeCuenta(props: {
  inicial: ValoresDeCuenta
  conTipo?: boolean
  textoDeGuardar: string
  enviando: boolean
  error?: string
  onGuardar: (valores: ValoresDeCuenta) => void
  onCancelar: () => void
}) {
  const id = useId()
  const [valores, setValores] = useState(props.inicial)

  function cambiar(cambios: Partial<ValoresDeCuenta>) {
    setValores({ ...valores, ...cambios })
  }

  function guardar(evento: FormEvent) {
    evento.preventDefault()
    props.onGuardar({ ...valores, saldo_inicial: valores.saldo_inicial || '0' })
  }

  return (
    <form onSubmit={guardar} className="space-y-4">
      <div>
        <label className="etiqueta" htmlFor={`${id}-nombre`}>
          Nombre
        </label>
        <input
          id={`${id}-nombre`}
          className="campo"
          type="text"
          placeholder="Lulo Bank, Billetera…"
          required
          maxLength={80}
          value={valores.nombre}
          onChange={(e) => cambiar({ nombre: e.target.value })}
        />
      </div>
      {props.conTipo && (
        <div>
          <label className="etiqueta" htmlFor={`${id}-tipo`}>
            Tipo
          </label>
          <select
            id={`${id}-tipo`}
            className="campo"
            value={valores.tipo}
            onChange={(e) => cambiar({ tipo: e.target.value as TipoDeCuenta })}
          >
            {Object.entries(TIPOS).map(([tipo, nombre]) => (
              <option key={tipo} value={tipo}>
                {nombre}
              </option>
            ))}
          </select>
        </div>
      )}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <div>
          <label className="etiqueta" htmlFor={`${id}-saldo`}>
            Saldo inicial (COP)
          </label>
          <input
            id={`${id}-saldo`}
            className="campo"
            type="number"
            step="0.01"
            min={-MONTO_MAXIMO}
            max={MONTO_MAXIMO}
            placeholder="0"
            value={valores.saldo_inicial}
            onChange={(e) => cambiar({ saldo_inicial: e.target.value })}
          />
        </div>
        <div>
          <label className="etiqueta" htmlFor={`${id}-fecha`}>
            Fecha de corte
          </label>
          <input
            id={`${id}-fecha`}
            className="campo"
            type="date"
            required
            value={valores.fecha_saldo_inicial}
            onChange={(e) => cambiar({ fecha_saldo_inicial: e.target.value })}
          />
        </div>
      </div>
      <p className="text-sm text-slate-500">
        El saldo inicial es la plata que la cuenta tenía en la fecha de corte. Solo lo que registres
        desde esa fecha cambia el saldo.
      </p>
      {props.error && (
        <p className="aviso-error" role="alert">
          {props.error}
        </p>
      )}
      <div className="flex justify-end gap-2">
        <button
          className="boton-secundario"
          type="button"
          onClick={props.onCancelar}
          disabled={props.enviando}
        >
          Cancelar
        </button>
        <button className="boton" type="submit" disabled={props.enviando}>
          {props.enviando ? 'Guardando…' : props.textoDeGuardar}
        </button>
      </div>
    </form>
  )
}
