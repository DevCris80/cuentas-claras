import { keepPreviousData, useMutation, useQuery } from '@tanstack/react-query'
import { Ellipsis, Pencil, SlidersHorizontal, Trash2 } from 'lucide-react'
import { useId, useState } from 'react'
import { Link } from 'react-router'
import { toast } from 'sonner'

import type { components } from '../api/schema'
import { Cargando } from '../componentes/Cargando'
import { ConfirmarEliminacion } from '../componentes/ConfirmarEliminacion'
import { EstadoVacio } from '../componentes/EstadoVacio'
import { FormularioDeMovimiento, RegistroRapido } from '../componentes/FormularioDeMovimiento'
import { PanelAdaptable } from '../componentes/PanelAdaptable'
import { SelectorDePeriodo } from '../componentes/SelectorDePeriodo'
import { MovimientoEnLista } from '../componentes/MovimientoEnLista'
import { IconoSuelto, NombreDeCuenta } from '../componentes/Paleta'
import { Alert, AlertDescription } from '../componentes/ui/alert'
import { Badge } from '../componentes/ui/badge'
import { Button } from '../componentes/ui/button'
import { Card } from '../componentes/ui/card'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '../componentes/ui/dropdown-menu'
import { Input } from '../componentes/ui/input'
import { Label } from '../componentes/ui/label'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '../componentes/ui/select'
import { ToggleGroup, ToggleGroupItem } from '../componentes/ui/toggle-group'
import { api, pedir } from '../lib/api'
import { CLAVES, useCategorias, useCuentas, useBolsillos } from '../lib/consultas'
import { esCuentaDeDinero } from '../lib/deudas'
import { formatearCOP, montoDesdeAPI } from '../lib/dinero'
import { formatearFecha } from '../lib/fechas'
import {
  TIPOS_DE_MOVIMIENTO,
  guardarConAviso,
  type Tipo,
  useRefrescarMovimientos,
  type ValoresDeMovimiento,
} from '../lib/movimientos'
import { useEsTactil } from '../lib/pantalla'
import { ATAJOS } from '../lib/periodos'

type Movimiento = components['schemas']['MovimientoLeido']
type Cuenta = components['schemas']['CuentaConSaldo']
type Categoria = components['schemas']['CategoriaLeida']

/** La última fecha que acepta la API. Con este tope el navegador limita el año a cuatro dígitos. */
const FECHA_MAXIMA = '9999-12-31'

/** Valor de los `Select` de filtros para «sin filtrar». Radix no acepta un valor vacío. */
const TODAS = '__todas__'

/** Los filtros de la lista, como los guardan sus campos: `''` es «sin filtrar por esto». */
interface Filtros {
  fecha_desde: string
  fecha_hasta: string
  tipo: Tipo | ''
  /** Vacía es «todas». */
  categorias: string[]
  cuenta_id: string
}

const SIN_FILTROS: Filtros = {
  fecha_desde: '',
  fecha_hasta: '',
  tipo: '',
  categorias: [],
  cuenta_id: '',
}

/** Cuántos filtros hay puestos. El rango de fechas cuenta como uno solo. */
function filtrosActivos(filtros: Filtros): number {
  const porFecha = filtros.fecha_desde !== '' || filtros.fecha_hasta !== ''
  return [porFecha, filtros.tipo !== '', filtros.categorias.length > 0, filtros.cuenta_id !== '']
    .filter(Boolean).length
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
  const tactil = useEsTactil()

  const cuentas = useCuentas()
  const categorias = useCategorias()
  const movimientos = useQuery({
    queryKey: [...CLAVES.movimientos, filtros],
    queryFn: () =>
      pedir(
        api.GET('/movimientos', {
          params: {
            // Un filtro vacío no se manda: la API no acepta `fecha_desde=`.
            query: {
              fecha_desde: filtros.fecha_desde || undefined,
              fecha_hasta: filtros.fecha_hasta || undefined,
              tipo: filtros.tipo || undefined,
              categoria_id: filtros.categorias.length ? filtros.categorias : undefined,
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
  // Un Movimiento nuevo solo se registra en cuentas de dinero; en las deudas, desde «Deuda».
  const cuentasDeDinero = cuentas.data?.filter(esCuentaDeDinero) ?? []
  const activos = filtrosActivos(filtros)
  const periodoElegido = ATAJOS.find((atajo) => {
    const { desde, hasta } = atajo.periodo()
    return filtros.fecha_desde === desde && filtros.fecha_hasta === hasta
  })

  return (
    <section className="space-y-5">
      <h1 className="text-xl font-semibold">Movimientos</h1>
      {error && (
        <Alert variant="destructivo">
          <AlertDescription>{error.message}</AlertDescription>
        </Alert>
      )}
      {!(cuentas.data && categorias.data) && !error && (
        <div className="space-y-5">
          {!tactil && (
            <Card className="p-5">
              <Cargando forma="formulario" />
            </Card>
          )}
          <Cargando forma="lista" />
        </div>
      )}
      {cuentas.data && categorias.data && (
        <>
          {cuentasDeDinero.length === 0 ? (
            <EstadoVacio
              accion={
                <Button asChild>
                  <Link to="/cuentas">Crear mi primera cuenta</Link>
                </Button>
              }
            >
              Para registrar un movimiento primero necesitas una cuenta.
            </EstadoVacio>
          ) : (
            // En pantallas táctiles se registra a pantalla completa desde el «+».
            !tactil && (
              <Card className="p-5">
                <RegistroRapido cuentas={cuentasDeDinero} categorias={categorias.data} />
              </Card>
            )
          )}
          <section aria-labelledby="titulo-lista">
            <div className="mb-2 flex min-h-9 items-center justify-between gap-2 pl-1">
              <h2 id="titulo-lista" className="text-sm font-semibold text-secundario">
                Registrados
              </h2>
              {/* Sin Movimientos y sin filtros no hay nada que acotar. */}
              {(activos > 0 || (movimientos.data?.length ?? 0) > 0) && (
                <Button
                  variant="ghost"
                  size="sm"
                  className={activos > 0 ? 'bg-hover text-texto' : ''}
                  type="button"
                  onClick={() => setFiltrosAbiertos(true)}
                >
                  <SlidersHorizontal />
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
            {(activos > 0 || (movimientos.data?.length ?? 0) > 0) && (
              <div className="mb-3 space-y-2">
                <SelectorDeTipo
                  filtros={filtros}
                  categorias={categorias.data}
                  onCambiar={setFiltros}
                />
                <SelectorDePeriodo
                  elegido={periodoElegido?.nombre ?? ''}
                  etiqueta="Período"
                  onElegir={({ desde, hasta }) =>
                    setFiltros({ ...filtros, fecha_desde: desde, fecha_hasta: hasta })
                  }
                  onQuitar={() => setFiltros({ ...filtros, fecha_desde: '', fecha_hasta: '' })}
                />
              </div>
            )}
            <PanelDeFiltros
              abierto={filtrosAbiertos}
              onCambiarAbierto={setFiltrosAbiertos}
              filtros={filtros}
              activos={activos}
              invertido={invertido}
              cuentas={cuentas.data}
              categorias={categorias.data}
              onCambiar={setFiltros}
            />
            {movimientos.error ? (
              <Alert variant="destructivo">
                <AlertDescription>{movimientos.error.message}</AlertDescription>
              </Alert>
            ) : invertido ? (
              <EstadoVacio
                accion={
                  <Button variant="secondary" onClick={() => setFiltrosAbiertos(true)}>
                    Corregir las fechas
                  </Button>
                }
              >
                La fecha «desde» quedó después de la fecha «hasta».
              </EstadoVacio>
            ) : !movimientos.data ? (
              <Cargando forma="lista" />
            ) : movimientos.data.length > 0 ? (
              <Card
                className={`overflow-hidden p-0 transition-opacity ${movimientos.isPlaceholderData ? 'opacity-60' : ''}`}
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
              <EstadoVacio
                accion={
                  <Button variant="secondary" onClick={() => setFiltros(SIN_FILTROS)}>
                    Limpiar filtros
                  </Button>
                }
              >
                Ningún movimiento coincide con los filtros.
              </EstadoVacio>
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
 * Los campos para acotar la lista, en un drawer en el celular y un `Dialog` en PC. Cada
 * cambio se aplica al instante: la lista de atrás ya se ve filtrada al cerrar.
 */
function PanelDeFiltros(props: {
  abierto: boolean
  onCambiarAbierto: (abierto: boolean) => void
  filtros: Filtros
  activos: number
  invertido: boolean
  cuentas: Cuenta[]
  categorias: Categoria[]
  onCambiar: (filtros: Filtros) => void
}) {
  const id = useId()
  const { filtros, activos } = props

  function cambiar(cambios: Partial<Filtros>) {
    props.onCambiar({ ...filtros, ...cambios })
  }

  return (
    <PanelAdaptable
      abierto={props.abierto}
      onCambiarAbierto={props.onCambiarAbierto}
      titulo="Filtrar movimientos"
    >
      <div className="space-y-4">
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
          <p className="text-sm text-gasto" role="alert">
            La fecha «desde» no puede ser posterior a la fecha «hasta».
          </p>
        )}
        <div>
          <p className="mb-1 text-sm font-medium text-secundario">Tipo</p>
          <SelectorDeTipo filtros={filtros} categorias={props.categorias} onCambiar={props.onCambiar} />
        </div>
        {/* Agrupadas por tipo: un mismo nombre puede existir como gasto y como ingreso. */}
        {TIPOS_DE_MOVIMIENTO.filter(({ tipo }) => !filtros.tipo || tipo === filtros.tipo).map(
          ({ tipo, nombre }) => {
            const delTipo = props.categorias.filter((c) => c.tipo === tipo)
            const titulo = `Categorías de ${nombre.toLowerCase()}`
            return (
              delTipo.length > 0 && (
                <div key={tipo}>
                  <p className="mb-1 text-sm font-medium text-secundario">{titulo}</p>
                  <ToggleGroup
                    type="multiple"
                    value={filtros.categorias}
                    aria-label={titulo}
                    className="flex w-full flex-wrap"
                    // El grupo devuelve todo lo marcado, también lo del otro tipo.
                    onValueChange={(categorias) => cambiar({ categorias })}
                  >
                    {delTipo.map((categoria) => (
                      <ToggleGroupItem
                        key={categoria.id}
                        value={categoria.id}
                        className="h-auto max-w-full min-h-10 py-1.5 pr-3.5 pl-1.5 break-words whitespace-normal"
                      >
                        <IconoSuelto color={categoria.color} icono={categoria.icono} />
                        {categoria.nombre}
                      </ToggleGroupItem>
                    ))}
                  </ToggleGroup>
                </div>
              )
            )
          },
        )}
        <div>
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
                  <NombreDeCuenta cuenta={cuenta} className="gap-2" />
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
        <div className="grid grid-cols-2 gap-2 pt-2">
          <Button
            variant="secondary"
            type="button"
            disabled={activos === 0}
            onClick={() => props.onCambiar(SIN_FILTROS)}
          >
            Limpiar
          </Button>
          <Button type="button" onClick={() => props.onCambiarAbierto(false)}>
            Listo
          </Button>
        </div>
      </div>
    </PanelAdaptable>
  )
}

function SelectorDeTipo({
  filtros,
  categorias,
  onCambiar,
}: {
  filtros: Filtros
  categorias: Categoria[]
  onCambiar: (filtros: Filtros) => void
}) {
  return (
    <ToggleGroup
      type="single"
      value={filtros.tipo || TODAS}
      aria-label="Tipo"
      className="grid w-full grid-cols-3"
      onValueChange={(valor) => {
        if (!valor) return
        const tipo = valor === TODAS ? '' : (valor as Tipo)
        onCambiar({
          ...filtros,
          tipo,
          // Se sueltan las categorías del otro tipo: dejarían la lista vacía.
          categorias: filtros.categorias.filter(
            (id) => !tipo || categorias.find((c) => c.id === id)?.tipo === tipo,
          ),
        })
      }}
    >
      <ToggleGroupItem value={TODAS}>Todos</ToggleGroupItem>
      {TIPOS_DE_MOVIMIENTO.map(({ tipo, nombre }) => (
        <ToggleGroupItem key={tipo} value={tipo}>
          {nombre}s
        </ToggleGroupItem>
      ))}
    </ToggleGroup>
  )
}

function FilaDeMovimiento(props: {
  movimiento: Movimiento
  cuentas: Cuenta[]
  categorias: Categoria[]
}) {
  const { movimiento } = props
  const refrescar = useRefrescarMovimientos()
  const [editando, setEditando] = useState(false)
  const [eliminando, setEliminando] = useState(false)
  const ruta = { params: { path: { movimiento_id: movimiento.id } } }
  const bolsillos = useBolsillos()
  const recargado = bolsillos.data?.find((b) => b.id === movimiento.recarga_bolsillo_id)

  const editar = useMutation({
    mutationFn: (valores: ValoresDeMovimiento) =>
      guardarConAviso(valores, () =>
        pedir(api.PATCH('/movimientos/{movimiento_id}', { ...ruta, body: valores })),
      ),
    onSuccess: async () => {
      toast.success('Movimiento actualizado.')
      await refrescar()
      setEditando(false)
    },
    onError: (error) => toast.error(error.message),
  })
  const eliminar = useMutation({
    mutationFn: () => pedir(api.DELETE('/movimientos/{movimiento_id}', ruta)),
    onSuccess: async () => {
      toast.success('Movimiento eliminado.')
      setEliminando(false)
      await refrescar()
    },
    onError: (error) => toast.error(error.message),
  })

  const esIngreso = movimiento.tipo === 'ingreso'
  const categoria = props.categorias.find((c) => c.id === movimiento.categoria_id)
  const titulo = movimiento.descripcion || (categoria?.nombre ?? '')
  // Se conserva la cuenta del movimiento sin mezclar cuentas de dinero con deudas: uno de
  // dinero solo ve cuentas de dinero; uno en deuda ve su deuda y las tarjetas.
  const cuentaDelMovimiento = props.cuentas.find((c) => c.id === movimiento.cuenta_id)
  const cuentasParaEditar =
    !cuentaDelMovimiento || esCuentaDeDinero(cuentaDelMovimiento)
      ? props.cuentas.filter(esCuentaDeDinero)
      : props.cuentas.filter(
          (c) =>
            c.id === movimiento.cuenta_id ||
            (c.tipo === 'deuda' && c.deuda?.tipo_deuda === 'tarjeta_de_credito'),
        )

  return (
    <MovimientoEnLista
      movimiento={movimiento}
      categoria={categoria}
      cuenta={props.cuentas.find((c) => c.id === movimiento.cuenta_id)}
      acciones={
        // Un solo botón: en el celular los detalles necesitan el ancho de la fila.
        <DropdownMenu modal={false}>
          <DropdownMenuTrigger asChild>
            <Button
              variant="ghost"
              size="icon"
              className="size-9"
              aria-label={`Acciones de ${titulo}`}
            >
              <Ellipsis />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end">
            <DropdownMenuItem onSelect={() => setEditando(true)}>
              <Pencil className="size-4 text-secundario" />
              Editar
            </DropdownMenuItem>
            <DropdownMenuItem className="text-gasto" onSelect={() => setEliminando(true)}>
              <Trash2 className="size-4" />
              Eliminar
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      }
    >
      <PanelAdaptable
        abierto={editando}
        onCambiarAbierto={setEditando}
        ocupado={editar.isPending}
        titulo="Editar movimiento"
      >
        <FormularioDeMovimiento
          inicial={{
            tipo: movimiento.tipo,
            monto: montoDesdeAPI(movimiento.monto),
            cuenta_id: movimiento.cuenta_id,
            categoria_id: movimiento.categoria_id,
            fecha: movimiento.fecha,
            descripcion: movimiento.descripcion,
            bolsillo_id: movimiento.bolsillo_id,
          }}
          cuentas={cuentasParaEditar}
          categorias={props.categorias}
          enviando={editar.isPending}
          onGuardar={editar.mutate}
          onCancelar={() => setEditando(false)}
        />
      </PanelAdaptable>

      <ConfirmarEliminacion
        abierto={eliminando}
        onCambiarAbierto={setEliminando}
        titulo={`¿Eliminar este ${esIngreso ? 'ingreso' : 'gasto'}?`}
        eliminando={eliminar.isPending}
        onConfirmar={() => eliminar.mutate()}
      >
        {titulo} de <strong className="text-texto">{formatearCOP(movimiento.monto)}</strong>, del{' '}
        {formatearFecha(movimiento.fecha)}.
        {movimiento.recarga_bolsillo_id &&
          ` También se revierte la recarga en el bolsillo ${recargado?.nombre ?? 'que recargó'}.`}{' '}
        No se puede deshacer.
      </ConfirmarEliminacion>
    </MovimientoEnLista>
  )
}
