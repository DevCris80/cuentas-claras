import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { type FormEvent, useId, useState } from 'react'
import { Link } from 'react-router'

import type { components } from '../api/schema'
import { api, pedir } from '../lib/api'
import { formatearCOP, MONTO_MAXIMO, montoParaCampo } from '../lib/dinero'
import { formatearFecha, hoy } from '../lib/fechas'

type Movimiento = components['schemas']['MovimientoLeido']
type Cuenta = components['schemas']['CuentaConSaldo']
type Categoria = components['schemas']['CategoriaLeida']
type Tipo = components['schemas']['TipoDeCategoria']

const CLAVE = ['movimientos']
// Las mismas claves que usan las pantallas de Cuentas y Categorías: comparten caché.
const CLAVE_DE_CUENTAS = ['cuentas']
const CLAVE_DE_CATEGORIAS = ['categorias']

const TIPOS: { tipo: Tipo; nombre: string }[] = [
  { tipo: 'gasto', nombre: 'Gasto' },
  { tipo: 'ingreso', nombre: 'Ingreso' },
]

/** Dónde se recuerda la última `Cuenta` usada, para no tener que elegirla en cada registro. */
const ULTIMA_CUENTA = 'cuentas-claras:ultima-cuenta'

function leerUltimaCuenta(): string {
  try {
    return localStorage.getItem(ULTIMA_CUENTA) ?? ''
  } catch {
    return '' // Sin almacenamiento (modo privado): se usa la primera cuenta.
  }
}

function recordarCuenta(cuentaId: string) {
  try {
    localStorage.setItem(ULTIMA_CUENTA, cuentaId)
  } catch {
    // Sin almacenamiento no se recuerda; registrar sigue funcionando.
  }
}

/** Tras cambiar un Movimiento también cambian los saldos de las Cuentas. */
function useRefrescar() {
  const consultas = useQueryClient()
  return () =>
    Promise.all([
      consultas.invalidateQueries({ queryKey: CLAVE }),
      consultas.invalidateQueries({ queryKey: CLAVE_DE_CUENTAS }),
    ])
}

export function Movimientos() {
  const cuentas = useQuery({
    queryKey: CLAVE_DE_CUENTAS,
    queryFn: () => pedir(api.GET('/cuentas')),
  })
  const categorias = useQuery({
    queryKey: CLAVE_DE_CATEGORIAS,
    queryFn: () => pedir(api.GET('/categorias')),
  })
  const movimientos = useQuery({ queryKey: CLAVE, queryFn: () => pedir(api.GET('/movimientos')) })
  const error = cuentas.error ?? categorias.error ?? movimientos.error
  const cargando = cuentas.isPending || categorias.isPending || movimientos.isPending

  return (
    <section className="space-y-5">
      <h1 className="text-xl font-bold">Movimientos</h1>
      {error && (
        <p className="aviso-error" role="alert">
          {error.message}
        </p>
      )}
      {cargando && !error && <p className="text-slate-500">Cargando…</p>}
      {cuentas.data && categorias.data && movimientos.data && (
        <>
          {cuentas.data.length === 0 ? (
            <p className="tarjeta text-slate-600">
              Para registrar un movimiento primero necesitas una cuenta.{' '}
              <Link className="font-medium text-teal-700 underline" to="/cuentas">
                Crea tu primera cuenta
              </Link>
              .
            </p>
          ) : (
            <RegistroRapido cuentas={cuentas.data} categorias={categorias.data} />
          )}
          <section aria-labelledby="titulo-lista">
            <h2
              id="titulo-lista"
              className="mb-2 px-1 text-sm font-semibold tracking-wide text-slate-500 uppercase"
            >
              Registrados
            </h2>
            {movimientos.data.length === 0 ? (
              <p className="tarjeta text-slate-500">Aún no has registrado movimientos.</p>
            ) : (
              <ul className="tarjeta divide-y divide-slate-100 p-0">
                {movimientos.data.map((movimiento) => (
                  <FilaDeMovimiento
                    key={movimiento.id}
                    movimiento={movimiento}
                    cuentas={cuentas.data}
                    categorias={categorias.data}
                  />
                ))}
              </ul>
            )}
          </section>
        </>
      )}
    </section>
  )
}

/** El formulario de arriba: pensado para anotar un gasto en efectivo con pocos toques. */
function RegistroRapido({ cuentas, categorias }: { cuentas: Cuenta[]; categorias: Categoria[] }) {
  const refrescar = useRefrescar()
  const [inicial, setInicial] = useState<ValoresDeMovimiento>(() => ({
    tipo: 'gasto',
    monto: '',
    cuenta_id: leerUltimaCuenta(),
    categoria_id: '',
    fecha: hoy(),
    descripcion: '',
  }))
  // Cada registro guardado vuelve a montar el formulario con sus nuevos valores iniciales.
  const [registrados, setRegistrados] = useState(0)

  const registrar = useMutation({
    mutationFn: (valores: ValoresDeMovimiento) =>
      pedir(api.POST('/movimientos', { body: valores })),
    onSuccess: async (_, valores) => {
      recordarCuenta(valores.cuenta_id)
      // Se conserva todo menos el monto y la descripción: lo siguiente suele ser parecido.
      setInicial({ ...valores, monto: '', descripcion: '' })
      setRegistrados((n) => n + 1)
      await refrescar()
    },
  })

  return (
    <div className="tarjeta space-y-3">
      <FormularioDeMovimiento
        key={registrados}
        inicial={inicial}
        cuentas={cuentas}
        categorias={categorias}
        enviando={registrar.isPending}
        error={registrar.error?.message}
        onGuardar={registrar.mutate}
      />
      {registrar.isSuccess && (
        <p className="rounded-lg bg-emerald-50 px-3 py-2 text-sm text-emerald-800" role="status">
          {registrar.data.tipo === 'gasto' ? 'Gasto' : 'Ingreso'} de{' '}
          {formatearCOP(registrar.data.monto)} registrado.
        </p>
      )}
    </div>
  )
}

function FilaDeMovimiento(props: {
  movimiento: Movimiento
  cuentas: Cuenta[]
  categorias: Categoria[]
}) {
  const { movimiento } = props
  const refrescar = useRefrescar()
  const [modo, setModo] = useState<'ver' | 'editar' | 'eliminar'>('ver')
  const ruta = { params: { path: { movimiento_id: movimiento.id } } }

  const editar = useMutation({
    mutationFn: (valores: ValoresDeMovimiento) =>
      pedir(api.PATCH('/movimientos/{movimiento_id}', { ...ruta, body: valores })),
    onSuccess: async () => {
      await refrescar()
      setModo('ver')
    },
  })
  const eliminar = useMutation({
    mutationFn: () => pedir(api.DELETE('/movimientos/{movimiento_id}', ruta)),
    onSuccess: refrescar,
  })

  function volver() {
    editar.reset()
    eliminar.reset()
    setModo('ver')
  }

  const esIngreso = movimiento.tipo === 'ingreso'
  const cuenta = props.cuentas.find((c) => c.id === movimiento.cuenta_id)?.nombre ?? ''
  const categoria = props.categorias.find((c) => c.id === movimiento.categoria_id)?.nombre ?? ''
  const titulo = movimiento.descripcion || categoria
  const monto = formatearCOP(esIngreso ? movimiento.monto : `-${movimiento.monto}`)

  if (modo === 'editar') {
    return (
      <li className="p-4">
        <h3 className="mb-3 font-semibold">Editar movimiento</h3>
        <FormularioDeMovimiento
          inicial={{
            tipo: movimiento.tipo,
            monto: montoParaCampo(movimiento.monto),
            cuenta_id: movimiento.cuenta_id,
            categoria_id: movimiento.categoria_id,
            fecha: movimiento.fecha,
            descripcion: movimiento.descripcion,
          }}
          cuentas={props.cuentas}
          categorias={props.categorias}
          enviando={editar.isPending}
          error={editar.error?.message}
          onGuardar={editar.mutate}
          onCancelar={volver}
        />
      </li>
    )
  }

  return (
    <li className="py-2 pr-1.5 pl-4">
      <div className="flex items-baseline justify-between gap-3 pt-1 pr-2.5">
        <p className="min-w-0 font-medium break-words">{titulo}</p>
        <p className={`shrink-0 font-semibold tabular-nums ${esIngreso ? 'text-emerald-700' : ''}`}>
          {monto}
        </p>
      </div>
      <div className="flex items-center justify-between gap-2">
        <p className="min-w-0 text-sm break-words text-slate-500">
          {formatearFecha(movimiento.fecha)}
          {movimiento.descripcion && ` · ${categoria}`} · {cuenta}
        </p>
        {modo === 'ver' && (
          <div className="flex shrink-0">
            <button
              className="rounded-lg px-3 py-2 text-sm font-medium text-teal-700 hover:bg-teal-50"
              type="button"
              aria-label={`Editar ${titulo}`}
              onClick={() => setModo('editar')}
            >
              Editar
            </button>
            <button
              className="boton-peligro"
              type="button"
              aria-label={`Eliminar ${titulo}`}
              onClick={() => setModo('eliminar')}
            >
              Eliminar
            </button>
          </div>
        )}
      </div>

      {modo === 'eliminar' && (
        <div className="mt-2 space-y-2 border-t border-slate-100 pt-3 pr-2.5 pb-1">
          <p className="text-sm break-words">
            ¿Eliminar este {esIngreso ? 'ingreso' : 'gasto'} de{' '}
            <strong>{formatearCOP(movimiento.monto)}</strong>? No se puede deshacer.
          </p>
          {eliminar.isError && (
            <p className="aviso-error" role="alert">
              {eliminar.error.message}
            </p>
          )}
          <div className="grid grid-cols-2 gap-2">
            <button
              className="boton-secundario"
              type="button"
              onClick={volver}
              disabled={eliminar.isPending}
            >
              Cancelar
            </button>
            <button
              className="boton-peligro border border-red-200 py-2.5 text-base"
              type="button"
              disabled={eliminar.isPending}
              onClick={() => eliminar.mutate()}
            >
              {eliminar.isPending ? 'Eliminando…' : 'Sí, eliminar'}
            </button>
          </div>
        </div>
      )}
    </li>
  )
}

interface ValoresDeMovimiento {
  tipo: Tipo
  monto: string
  cuenta_id: string
  categoria_id: string
  fecha: string
  descripcion: string
}

const OPCION =
  'block border border-slate-300 bg-white text-center font-medium text-slate-700 ' +
  'peer-checked:border-teal-700 peer-checked:bg-teal-50 peer-checked:text-teal-800 ' +
  'peer-focus-visible:ring-2 peer-focus-visible:ring-teal-600/40'

/**
 * Formulario compartido por registrar y editar. Con `onCancelar` es el de editar
 * (Cancelar / Guardar); sin él, el de registro rápido, con un solo botón ancho.
 * Espera al menos una `Cuenta`.
 */
function FormularioDeMovimiento(props: {
  inicial: ValoresDeMovimiento
  cuentas: Cuenta[]
  categorias: Categoria[]
  enviando: boolean
  error?: string
  onGuardar: (valores: ValoresDeMovimiento) => void
  onCancelar?: () => void
}) {
  const id = useId()
  const [valores, setValores] = useState(props.inicial)
  const [faltaCategoria, setFaltaCategoria] = useState(false)

  // La cuenta recordada pudo haberse eliminado: entonces se usa la primera.
  const cuentaId = props.cuentas.some((c) => c.id === valores.cuenta_id)
    ? valores.cuenta_id
    : (props.cuentas[0]?.id ?? '')
  const delTipo = props.categorias.filter((c) => c.tipo === valores.tipo)
  const categoriaElegida = delTipo.some((c) => c.id === valores.categoria_id)

  function cambiar(cambios: Partial<ValoresDeMovimiento>) {
    setValores({ ...valores, ...cambios })
  }

  function guardar(evento: FormEvent) {
    evento.preventDefault()
    if (!categoriaElegida) {
      setFaltaCategoria(true)
      return
    }
    props.onGuardar({ ...valores, cuenta_id: cuentaId, descripcion: valores.descripcion.trim() })
  }

  return (
    <form onSubmit={guardar} className="space-y-4">
      <fieldset>
        <legend className="sr-only">Tipo de movimiento</legend>
        <div className="grid grid-cols-2 gap-2">
          {TIPOS.map(({ tipo, nombre }) => (
            <label key={tipo} className="cursor-pointer">
              <input
                className="peer sr-only"
                type="radio"
                name={`${id}-tipo`}
                value={tipo}
                checked={valores.tipo === tipo}
                // Las categorías son de un solo tipo: al cambiarlo hay que volver a elegir.
                onChange={() => cambiar({ tipo, categoria_id: '' })}
              />
              <span className={`${OPCION} rounded-lg px-3 py-2.5`}>{nombre}</span>
            </label>
          ))}
        </div>
      </fieldset>

      <div>
        <div className="flex items-baseline justify-between gap-2">
          <label className="etiqueta" htmlFor={`${id}-monto`}>
            Monto (COP)
          </label>
          {Number(valores.monto) > 0 && (
            <span className="text-sm text-slate-500 tabular-nums" aria-hidden="true">
              {formatearCOP(valores.monto)}
            </span>
          )}
        </div>
        <input
          id={`${id}-monto`}
          className="campo text-xl font-semibold tabular-nums"
          type="number"
          inputMode="decimal"
          step="0.01"
          min="0.01"
          max={MONTO_MAXIMO}
          placeholder="0"
          required
          value={valores.monto}
          onChange={(e) => cambiar({ monto: e.target.value })}
        />
      </div>

      {delTipo.length === 0 ? (
        <p className="rounded-lg bg-slate-100 px-3 py-2.5 text-sm text-slate-700">
          Aún no tienes categorías de {valores.tipo}.{' '}
          <Link className="font-medium text-teal-700 underline" to="/categorias">
            Crea una en Categorías
          </Link>
          .
        </p>
      ) : (
        <fieldset>
          <legend className="etiqueta">Categoría</legend>
          <div className="flex flex-wrap gap-2">
            {delTipo.map((categoria) => (
              <label key={categoria.id} className="max-w-full cursor-pointer">
                <input
                  className="peer sr-only"
                  type="radio"
                  name={`${id}-categoria`}
                  value={categoria.id}
                  checked={valores.categoria_id === categoria.id}
                  onChange={() => {
                    cambiar({ categoria_id: categoria.id })
                    setFaltaCategoria(false)
                  }}
                />
                <span className={`${OPCION} rounded-full px-3.5 py-2 text-sm break-words`}>
                  {categoria.nombre}
                </span>
              </label>
            ))}
          </div>
          {faltaCategoria && !categoriaElegida && (
            <p className="mt-2 text-sm text-red-700" role="alert">
              Elige una categoría.
            </p>
          )}
        </fieldset>
      )}

      <div className="grid grid-cols-2 gap-3">
        <div className="min-w-0">
          <label className="etiqueta" htmlFor={`${id}-cuenta`}>
            Cuenta
          </label>
          <select
            id={`${id}-cuenta`}
            className="campo"
            value={cuentaId}
            onChange={(e) => cambiar({ cuenta_id: e.target.value })}
          >
            {props.cuentas.map((cuenta) => (
              <option key={cuenta.id} value={cuenta.id}>
                {cuenta.nombre}
              </option>
            ))}
          </select>
        </div>
        <div className="min-w-0">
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
          placeholder="Almuerzo, taxi…"
          maxLength={200}
          value={valores.descripcion}
          onChange={(e) => cambiar({ descripcion: e.target.value })}
        />
      </div>

      {props.error && (
        <p className="aviso-error" role="alert">
          {props.error}
        </p>
      )}

      {props.onCancelar ? (
        <div className="grid grid-cols-2 gap-2">
          <button
            className="boton-secundario"
            type="button"
            onClick={props.onCancelar}
            disabled={props.enviando}
          >
            Cancelar
          </button>
          <button className="boton" type="submit" disabled={props.enviando}>
            {props.enviando ? 'Guardando…' : 'Guardar'}
          </button>
        </div>
      ) : (
        <button
          className="boton w-full"
          type="submit"
          disabled={props.enviando || delTipo.length === 0}
        >
          {props.enviando ? 'Guardando…' : `Registrar ${valores.tipo}`}
        </button>
      )}
    </form>
  )
}
