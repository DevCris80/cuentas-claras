import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { type FormEvent, useId, useState } from 'react'
import { Link } from 'react-router'
import { toast } from 'sonner'

import type { components } from '../api/schema'
import { CampoMonto } from '../componentes/CampoMonto'
import { EstadoVacio } from '../componentes/EstadoVacio'
import { IconoDeCategoria, IconoSuelto, PuntoDeColor } from '../componentes/Paleta'
import { Alert, AlertDescription } from '../componentes/ui/alert'
import { Badge } from '../componentes/ui/badge'
import { Button } from '../componentes/ui/button'
import { Card } from '../componentes/ui/card'
import { Input } from '../componentes/ui/input'
import { Label } from '../componentes/ui/label'
import {
  Select,
  SelectContent,
  SelectGroup,
  SelectItem,
  SelectLabel,
  SelectTrigger,
  SelectValue,
} from '../componentes/ui/select'
import { ToggleGroup, ToggleGroupItem } from '../componentes/ui/toggle-group'
import { api, pedir } from '../lib/api'
import { formatearCOP, montoDesdeAPI, montoParaAPI } from '../lib/dinero'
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

/** La última fecha que acepta la API. Con este tope el navegador limita el año a cuatro dígitos. */
const FECHA_MAXIMA = '9999-12-31'

/** Valor de los `Select` de filtros para «sin filtrar». Radix no acepta un valor vacío. */
const TODAS = '__todas__'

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

/** Tras cambiar un Movimiento también cambian los saldos de las Cuentas y los reportes. */
function useRefrescar() {
  const consultas = useQueryClient()
  return () =>
    Promise.all([
      // Por prefijo: refresca la lista con cualquier combinación de filtros.
      consultas.invalidateQueries({ queryKey: CLAVE }),
      consultas.invalidateQueries({ queryKey: CLAVE_DE_CUENTAS }),
      // El inicio muestra el reporte del mes: se actualiza al registrar desde el «+».
      consultas.invalidateQueries({ queryKey: ['reportes'] }),
    ])
}

/** Los filtros de la lista, como los guardan sus campos: `''` es «sin filtrar por esto». */
interface Filtros {
  fecha_desde: string
  fecha_hasta: string
  categoria_id: string
  cuenta_id: string
}

const SIN_FILTROS: Filtros = { fecha_desde: '', fecha_hasta: '', categoria_id: '', cuenta_id: '' }

/** Cuántos filtros hay puestos. El rango de fechas cuenta como uno solo. */
function filtrosActivos(filtros: Filtros): number {
  const porFecha = filtros.fecha_desde !== '' || filtros.fecha_hasta !== ''
  return Number(porFecha) + Number(filtros.categoria_id !== '') + Number(filtros.cuenta_id !== '')
}

/** La API rechaza un rango al revés: mejor avisar aquí que pedírselo. */
function rangoInvertido({ fecha_desde, fecha_hasta }: Filtros): boolean {
  // Las fechas ISO de cuatro dígitos de año se ordenan igual que su texto.
  return fecha_desde !== '' && fecha_hasta !== '' && fecha_desde > fecha_hasta
}

export function Movimientos() {
  const [filtros, setFiltros] = useState(SIN_FILTROS)
  const [filtrosAbiertos, setFiltrosAbiertos] = useState(false)
  const invertido = rangoInvertido(filtros)

  const cuentas = useQuery({
    queryKey: CLAVE_DE_CUENTAS,
    queryFn: () => pedir(api.GET('/cuentas')),
  })
  const categorias = useQuery({
    queryKey: CLAVE_DE_CATEGORIAS,
    queryFn: () => pedir(api.GET('/categorias')),
  })
  const movimientos = useQuery({
    queryKey: [...CLAVE, filtros],
    queryFn: () =>
      pedir(
        api.GET('/movimientos', {
          params: {
            // Un filtro vacío no se manda: la API no acepta `fecha_desde=`.
            query: {
              fecha_desde: filtros.fecha_desde || undefined,
              fecha_hasta: filtros.fecha_hasta || undefined,
              categoria_id: filtros.categoria_id || undefined,
              cuenta_id: filtros.cuenta_id || undefined,
            },
          },
        }),
      ),
    enabled: !invertido,
    // Al cambiar un filtro se sigue viendo la lista anterior hasta que llega la nueva.
    placeholderData: keepPreviousData,
  })
  const error = cuentas.error ?? categorias.error
  const activos = filtrosActivos(filtros)

  return (
    <section className="space-y-5">
      <h1 className="text-xl font-semibold">Movimientos</h1>
      {error && (
        <Alert variant="destructivo">
          <AlertDescription>{error.message}</AlertDescription>
        </Alert>
      )}
      {!(cuentas.data && categorias.data) && !error && (
        <p className="text-secundario">Cargando…</p>
      )}
      {cuentas.data && categorias.data && (
        <>
          {cuentas.data.length === 0 ? (
            <Card className="p-5 text-secundario">
              Para registrar un movimiento primero necesitas una cuenta.{' '}
              <Link className="font-medium text-acento-texto underline" to="/cuentas">
                Crea tu primera cuenta
              </Link>
              .
            </Card>
          ) : (
            <Card className="p-5">
              <RegistroRapido cuentas={cuentas.data} categorias={categorias.data} />
            </Card>
          )}
          <section aria-labelledby="titulo-lista">
            <BarraDeFiltros
              filtros={filtros}
              activos={activos}
              invertido={invertido}
              // Sin Movimientos y sin filtros no hay nada que acotar.
              disponible={activos > 0 || (movimientos.data?.length ?? 0) > 0}
              cuentas={cuentas.data}
              categorias={categorias.data}
              abierta={filtrosAbiertos}
              onAlternar={() => setFiltrosAbiertos(!filtrosAbiertos)}
              onCambiar={setFiltros}
            />
            {movimientos.error ? (
              <Alert variant="destructivo">
                <AlertDescription>{movimientos.error.message}</AlertDescription>
              </Alert>
            ) : !movimientos.data ? (
              <p className="text-secundario">Cargando…</p>
            ) : movimientos.data.length > 0 ? (
              <Card
                className={`overflow-hidden p-0 ${movimientos.isPlaceholderData ? 'opacity-60' : ''}`}
              >
                <ul className="divide-y divide-borde">
                  {movimientos.data.map((movimiento) => (
                    <FilaDeMovimiento
                      key={movimiento.id}
                      movimiento={movimiento}
                      cuentas={cuentas.data}
                      categorias={categorias.data}
                    />
                  ))}
                </ul>
              </Card>
            ) : activos > 0 ? (
              <Card className="space-y-3 p-5 text-secundario">
                <p>Ningún movimiento coincide con los filtros.</p>
                {/* Con la barra abierta ya hay un «Limpiar filtros» justo encima. */}
                {!filtrosAbiertos && (
                  <Button variant="secondary" className="w-full" onClick={() => setFiltros(SIN_FILTROS)}>
                    Limpiar filtros
                  </Button>
                )}
              </Card>
            ) : (
              <EstadoVacio>Aún no has registrado movimientos.</EstadoVacio>
            )}
          </section>
        </>
      )}
    </section>
  )
}

/**
 * El título de la lista con el botón «Filtros» y, al abrirlo, los campos para acotarla.
 * Plegada por defecto para que en el celular la lista quede cerca del formulario; el
 * botón dice cuántos filtros hay puestos.
 */
function BarraDeFiltros(props: {
  filtros: Filtros
  activos: number
  invertido: boolean
  disponible: boolean
  cuentas: Cuenta[]
  categorias: Categoria[]
  abierta: boolean
  onAlternar: () => void
  onCambiar: (filtros: Filtros) => void
}) {
  const id = useId()
  const { filtros, activos, abierta } = props

  function cambiar(cambios: Partial<Filtros>) {
    props.onCambiar({ ...filtros, ...cambios })
  }

  return (
    <>
      <div className="mb-2 flex min-h-9 items-center justify-between gap-2 pl-1">
        <h2
          id="titulo-lista"
          className="text-sm font-semibold text-secundario"
        >
          Registrados
        </h2>
        {props.disponible && (
          <Button
            variant="ghost"
            size="sm"
            className={abierta || activos > 0 ? 'bg-hover text-texto' : ''}
            type="button"
            aria-expanded={abierta}
            aria-controls={`${id}-filtros`}
            onClick={props.onAlternar}
          >
            Filtros
            {activos > 0 && (
              <Badge variant="acento">
                {activos}
                <span className="sr-only"> {activos === 1 ? 'activo' : 'activos'}</span>
              </Badge>
            )}
          </Button>
        )}
      </div>
      {props.disponible && abierta && (
        <Card id={`${id}-filtros`} className="mb-3 space-y-3 p-4">
          <div className="grid grid-cols-2 gap-3">
            <div className="min-w-0">
              <Label htmlFor={`${id}-desde`}>Desde</Label>
              <Input
                id={`${id}-desde`}
                type="date"
                max={filtros.fecha_hasta || FECHA_MAXIMA}
                value={filtros.fecha_desde}
                onChange={(e) => cambiar({ fecha_desde: e.target.value })}
              />
            </div>
            <div className="min-w-0">
              <Label htmlFor={`${id}-hasta`}>Hasta</Label>
              <Input
                id={`${id}-hasta`}
                type="date"
                min={filtros.fecha_desde || undefined}
                max={FECHA_MAXIMA}
                value={filtros.fecha_hasta}
                onChange={(e) => cambiar({ fecha_hasta: e.target.value })}
              />
            </div>
          </div>
          {props.invertido && (
            <Alert variant="destructivo">
              <AlertDescription>
                La fecha «desde» no puede ser posterior a la fecha «hasta».
              </AlertDescription>
            </Alert>
          )}
          <div className="grid grid-cols-2 gap-3">
            <div className="min-w-0">
              <Label htmlFor={`${id}-categoria`}>Categoría</Label>
              <Select
                value={filtros.categoria_id || TODAS}
                onValueChange={(valor) =>
                  cambiar({ categoria_id: valor === TODAS ? '' : valor })
                }
              >
                <SelectTrigger id={`${id}-categoria`}>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value={TODAS}>Todas</SelectItem>
                  {/* Agrupadas por tipo: un mismo nombre puede existir como gasto y como ingreso. */}
                  {TIPOS.map(({ tipo, nombre }) => {
                    const delTipo = props.categorias.filter((c) => c.tipo === tipo)
                    return (
                      delTipo.length > 0 && (
                        <SelectGroup key={tipo}>
                          <SelectLabel>{`${nombre}s`}</SelectLabel>
                          {delTipo.map((categoria) => (
                            <SelectItem key={categoria.id} value={categoria.id}>
                              <span className="inline-flex items-center gap-2">
                                <IconoSuelto color={categoria.color} icono={categoria.icono} />
                                {categoria.nombre}
                              </span>
                            </SelectItem>
                          ))}
                        </SelectGroup>
                      )
                    )
                  })}
                </SelectContent>
              </Select>
            </div>
            <div className="min-w-0">
              <Label htmlFor={`${id}-cuenta`}>Cuenta</Label>
              <Select
                value={filtros.cuenta_id || TODAS}
                onValueChange={(valor) => cambiar({ cuenta_id: valor === TODAS ? '' : valor })}
              >
                <SelectTrigger id={`${id}-cuenta`}>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value={TODAS}>Todas</SelectItem>
                  {props.cuentas.map((cuenta) => (
                    <SelectItem key={cuenta.id} value={cuenta.id}>
                      <span className="inline-flex items-center gap-2">
                        <PuntoDeColor color={cuenta.color} />
                        {cuenta.nombre}
                      </span>
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </div>
          {activos > 0 && (
            <Button
              variant="secondary"
              className="w-full"
              type="button"
              onClick={() => props.onCambiar(SIN_FILTROS)}
            >
              Limpiar filtros
            </Button>
          )}
        </Card>
      )}
    </>
  )
}

/**
 * El registro rápido: pensado para anotar un gasto en efectivo con pocos toques. Lo usan
 * esta pantalla y el botón «+» de la navegación (`componentes/RegistroDeMovimiento`).
 */
export function RegistroRapido({
  cuentas,
  categorias,
  onRegistrado,
}: {
  cuentas: Cuenta[]
  categorias: Categoria[]
  onRegistrado?: () => void
}) {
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
    onSuccess: async (data, valores) => {
      recordarCuenta(valores.cuenta_id)
      toast.success(
        `${data.tipo === 'gasto' ? 'Gasto' : 'Ingreso'} de ${formatearCOP(data.monto)} registrado.`,
      )
      // Se conserva todo menos el monto y la descripción: lo siguiente suele ser parecido.
      setInicial({ ...valores, monto: '', descripcion: '' })
      setRegistrados((n) => n + 1)
      onRegistrado?.()
      await refrescar()
    },
    onError: (error) => toast.error(error.message),
  })

  return (
    <FormularioDeMovimiento
      key={registrados}
      inicial={inicial}
      cuentas={cuentas}
      categorias={categorias}
      enviando={registrar.isPending}
      onGuardar={registrar.mutate}
    />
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
      toast.success('Movimiento actualizado.')
      await refrescar()
      setModo('ver')
    },
    onError: (error) => toast.error(error.message),
  })
  const eliminar = useMutation({
    mutationFn: () => pedir(api.DELETE('/movimientos/{movimiento_id}', ruta)),
    onSuccess: async () => {
      toast.success('Movimiento eliminado.')
      await refrescar()
    },
    onError: (error) => toast.error(error.message),
  })

  function volver() {
    editar.reset()
    eliminar.reset()
    setModo('ver')
  }

  const esIngreso = movimiento.tipo === 'ingreso'
  const laCuenta = props.cuentas.find((c) => c.id === movimiento.cuenta_id)
  const laCategoria = props.categorias.find((c) => c.id === movimiento.categoria_id)
  const cuenta = laCuenta?.nombre ?? ''
  const categoria = laCategoria?.nombre ?? ''
  const titulo = movimiento.descripcion || categoria

  if (modo === 'editar') {
    return (
      <li className="p-5">
        <h3 className="mb-3 font-semibold">Editar movimiento</h3>
        <FormularioDeMovimiento
          inicial={{
            tipo: movimiento.tipo,
            monto: montoDesdeAPI(movimiento.monto),
            cuenta_id: movimiento.cuenta_id,
            categoria_id: movimiento.categoria_id,
            fecha: movimiento.fecha,
            descripcion: movimiento.descripcion,
          }}
          cuentas={props.cuentas}
          categorias={props.categorias}
          enviando={editar.isPending}
          onGuardar={editar.mutate}
          onCancelar={volver}
        />
      </li>
    )
  }

  return (
    <li className="flex gap-3 py-2 pr-2 pl-3">
      {laCategoria && (
        <IconoDeCategoria color={laCategoria.color} icono={laCategoria.icono} className="mt-1" />
      )}
      <div className="min-w-0 flex-1">
        <div className="flex items-baseline justify-between gap-3 pt-1 pr-2">
          <p className="min-w-0 font-medium break-words">{titulo}</p>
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
        <div className="flex items-center justify-between gap-2">
          <p className="min-w-0 text-sm break-words text-secundario">
            {formatearFecha(movimiento.fecha)}
            {movimiento.descripcion && ` · ${categoria}`} ·{' '}
            <span className="inline-flex items-center gap-1 whitespace-nowrap">
              {laCuenta && <PuntoDeColor color={laCuenta.color} className="size-2" />}
              {cuenta}
            </span>
          </p>
          {modo === 'ver' && (
            <div className="flex shrink-0">
              <Button
                variant="ghost"
                size="sm"
                aria-label={`Editar ${titulo}`}
                onClick={() => setModo('editar')}
              >
                Editar
              </Button>
              <Button
                variant="ghost-destructive"
                size="sm"
                aria-label={`Eliminar ${titulo}`}
                onClick={() => setModo('eliminar')}
              >
                Eliminar
              </Button>
            </div>
          )}
        </div>

        {modo === 'eliminar' && (
          <div className="mt-2 space-y-2 border-t border-borde pt-3 pr-2 pb-1">
            <p className="text-sm break-words">
              ¿Eliminar este {esIngreso ? 'ingreso' : 'gasto'} de{' '}
              <strong>{formatearCOP(movimiento.monto)}</strong>? No se puede deshacer.
            </p>
            <div className="grid grid-cols-2 gap-2">
              <Button
                variant="secondary"
                size="sm"
                type="button"
                onClick={volver}
                disabled={eliminar.isPending}
              >
                Cancelar
              </Button>
              <Button
                variant="destructive"
                size="sm"
                type="button"
                disabled={eliminar.isPending}
                onClick={() => eliminar.mutate()}
              >
                {eliminar.isPending ? 'Eliminando…' : 'Sí, eliminar'}
              </Button>
            </div>
          </div>
        )}
      </div>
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
  onGuardar: (valores: ValoresDeMovimiento) => void
  onCancelar?: () => void
}) {
  const id = useId()
  const [valores, setValores] = useState(props.inicial)
  const [faltaCategoria, setFaltaCategoria] = useState(false)
  const [faltaMonto, setFaltaMonto] = useState(false)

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
    const monto = montoParaAPI(valores.monto)
    if (monto === '' || Number(monto) <= 0) {
      setFaltaMonto(true)
      return
    }
    props.onGuardar({
      ...valores,
      monto,
      cuenta_id: cuentaId,
      descripcion: valores.descripcion.trim(),
    })
  }

  return (
    <form onSubmit={guardar} className="space-y-4">
      <div>
        <p className="mb-1 text-sm font-medium text-secundario">Tipo de movimiento</p>
        <ToggleGroup
          type="single"
          value={valores.tipo}
          aria-label="Tipo de movimiento"
          className="grid w-full grid-cols-2"
          onValueChange={(valor) => {
            if (!valor) return
            // Las categorías son de un solo tipo: al cambiarlo hay que volver a elegir.
            cambiar({ tipo: valor as Tipo, categoria_id: '' })
          }}
        >
          {TIPOS.map(({ tipo, nombre }) => (
            <ToggleGroupItem key={tipo} value={tipo}>
              {nombre}
            </ToggleGroupItem>
          ))}
        </ToggleGroup>
      </div>

      <div>
        <Label htmlFor={`${id}-monto`}>Monto (COP)</Label>
        <CampoMonto
          id={`${id}-monto`}
          className="text-xl font-semibold"
          valor={valores.monto}
          onCambiar={(monto) => {
            cambiar({ monto })
            setFaltaMonto(false)
          }}
          required
        />
        {faltaMonto && (
          <p className="mt-2 text-sm text-gasto" role="alert">
            Escribe un monto mayor que cero.
          </p>
        )}
      </div>

      {delTipo.length === 0 ? (
        <Card className="p-4 text-sm text-secundario">
          Aún no tienes categorías de {valores.tipo}.{' '}
          <Link className="font-medium text-acento-texto underline" to="/categorias">
            Crea una en Categorías
          </Link>
          .
        </Card>
      ) : (
        <div>
          <p className="mb-1 text-sm font-medium text-secundario">Categoría</p>
          <ToggleGroup
            type="single"
            value={categoriaElegida ? valores.categoria_id : ''}
            aria-label="Categoría"
            className="flex w-full flex-wrap"
            onValueChange={(valor) => {
              if (!valor) return
              cambiar({ categoria_id: valor })
              setFaltaCategoria(false)
            }}
          >
            {delTipo.map((categoria) => (
              <ToggleGroupItem
                key={categoria.id}
                value={categoria.id}
                className="max-w-full px-3.5 py-2 text-sm break-words"
              >
                <IconoSuelto color={categoria.color} icono={categoria.icono} />
                {categoria.nombre}
              </ToggleGroupItem>
            ))}
          </ToggleGroup>
          {faltaCategoria && !categoriaElegida && (
            <p className="mt-2 text-sm text-gasto" role="alert">
              Elige una categoría.
            </p>
          )}
        </div>
      )}

      <div className="grid grid-cols-2 gap-3">
        <div className="min-w-0">
          <Label htmlFor={`${id}-cuenta`}>Cuenta</Label>
          <Select value={cuentaId} onValueChange={(valor) => cambiar({ cuenta_id: valor })}>
            <SelectTrigger id={`${id}-cuenta`}>
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {props.cuentas.map((cuenta) => (
                <SelectItem key={cuenta.id} value={cuenta.id}>
                  <span className="inline-flex items-center gap-2">
                    <PuntoDeColor color={cuenta.color} />
                    {cuenta.nombre}
                  </span>
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
        <div className="min-w-0">
          <Label htmlFor={`${id}-fecha`}>Fecha</Label>
          <Input
            id={`${id}-fecha`}
            type="date"
            required
            value={valores.fecha}
            onChange={(e) => cambiar({ fecha: e.target.value })}
          />
        </div>
      </div>

      <div>
        <Label htmlFor={`${id}-descripcion`}>
          Descripción <span className="font-normal text-secundario">(opcional)</span>
        </Label>
        <Input
          id={`${id}-descripcion`}
          type="text"
          placeholder="Almuerzo, taxi…"
          maxLength={200}
          value={valores.descripcion}
          onChange={(e) => cambiar({ descripcion: e.target.value })}
        />
      </div>

      {props.onCancelar ? (
        <div className="grid grid-cols-2 gap-2">
          <Button
            variant="secondary"
            type="button"
            onClick={props.onCancelar}
            disabled={props.enviando}
          >
            Cancelar
          </Button>
          <Button type="submit" disabled={props.enviando}>
            {props.enviando ? 'Guardando…' : 'Guardar'}
          </Button>
        </div>
      ) : (
        <Button className="w-full" type="submit" disabled={props.enviando || delTipo.length === 0}>
          {props.enviando ? 'Guardando…' : `Registrar ${valores.tipo}`}
        </Button>
      )}
    </form>
  )
}
