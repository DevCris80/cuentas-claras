import { useMutation, useQueryClient } from '@tanstack/react-query'
import { type FormEvent, useId, useState } from 'react'
import { Link } from 'react-router'
import { toast } from 'sonner'

import type { components } from '@/api/schema'
import { api, pedir } from '@/lib/api'
import { bolsilloPreseleccionado } from '@/lib/bolsillos'
import { CLAVES, useBolsillos, useCategorias, useCuentas } from '@/lib/consultas'
import {
  type AccionDeDeuda,
  accionesDeDeuda,
  accionInicialDeDeuda,
  errorDePago,
  esCuentaDeDinero,
  saldoParaCampo,
} from '@/lib/deudas'
import { formatearCOP, montoParaAPI } from '@/lib/dinero'
import { hoy } from '@/lib/fechas'
import {
  guardarConAviso,
  leerUltimaCuenta,
  recordarCuenta,
  useRefrescarMovimientos,
  type ValoresDeMovimiento,
} from '@/lib/movimientos'
import { useEsTactil } from '@/lib/pantalla'
import { cn } from '@/lib/utilidades'
import { CampoMonto } from './CampoMonto'
import { Cargando } from './Cargando'
import { EstadoVacio } from './EstadoVacio'
import { SelectorDeBolsillo } from './FormularioDeMovimiento'
import { IconoSuelto, NombreDeCuenta } from './Paleta'
import { PanelAdaptable } from './PanelAdaptable'
import { Alert, AlertDescription } from './ui/alert'
import { Button } from './ui/button'
import { Input } from './ui/input'
import { Label } from './ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from './ui/select'
import { ToggleGroup, ToggleGroupItem } from './ui/toggle-group'

type Cuenta = components['schemas']['CuentaConSaldo']
type Categoria = components['schemas']['CategoriaLeida']

/** Dónde se recuerda la última `Deuda` elegida a mano, para no tener que buscarla de nuevo. */
const ULTIMA_DEUDA = 'cuentas-claras:ultima-deuda'

function leerUltimaDeuda(): string {
  try {
    return localStorage.getItem(ULTIMA_DEUDA) ?? ''
  } catch {
    return '' // Sin almacenamiento (modo privado): se usa la primera deuda.
  }
}

function recordarDeuda(deudaId: string) {
  try {
    localStorage.setItem(ULTIMA_DEUDA, deudaId)
  } catch {
    // Sin almacenamiento no se recuerda; registrar sigue funcionando.
  }
}

/**
 * Registro rápido en una `Deuda` desde cualquier pantalla: un «Abono» (una Transferencia
 * desde una cuenta de dinero) o, solo en tarjetas de crédito, un «Gasto» (un Movimiento).
 * Drawer a pantalla completa en táctil y `Dialog` en PC.
 */
export function RegistroDeDeuda(props: {
  abierto: boolean
  onCambiarAbierto: (abierto: boolean) => void
  /** La deuda con que abre, p. ej. desde «Registrar pago». */
  deudaInicialId?: string
  /** La acción con que abre; sin ella, la tarjeta obliga a elegir. */
  accionInicial?: AccionDeDeuda
}) {
  const [ocupado, setOcupado] = useState(false)
  return (
    <PanelAdaptable
      abierto={props.abierto}
      onCambiarAbierto={props.onCambiarAbierto}
      ocupado={ocupado}
      titulo={props.accionInicial === 'abono' ? 'Registrar abono' : 'Registrar en deuda'}
      pantallaCompletaEnTactil
    >
      {/* `key`: cada apertura con otra deuda o acción vuelve a empezar con sus valores. */}
      <ContenidoDelRegistro
        key={`${props.deudaInicialId ?? 'libre'}:${props.accionInicial ?? 'libre'}`}
        deudaInicialId={props.deudaInicialId}
        accionInicial={props.accionInicial}
        onOcupado={setOcupado}
        onRegistrado={() => props.onCambiarAbierto(false)}
      />
    </PanelAdaptable>
  )
}

function ContenidoDelRegistro(props: {
  deudaInicialId?: string
  accionInicial?: AccionDeDeuda
  onOcupado: (ocupado: boolean) => void
  onRegistrado: () => void
}) {
  const cuentas = useCuentas()
  const categorias = useCategorias()
  const bolsillos = useBolsillos()
  const error = cuentas.error ?? categorias.error ?? bolsillos.error

  if (error) {
    return (
      <Alert variant="destructivo">
        <AlertDescription>{error.message}</AlertDescription>
      </Alert>
    )
  }
  if (!(cuentas.data && categorias.data && bolsillos.data)) return <Cargando forma="formulario" />

  const deudas = cuentas.data.filter((c) => c.tipo === 'deuda')
  if (deudas.length === 0) {
    return (
      <EstadoVacio
        accion={
          <Button asChild>
            <Link to="/cuentas/deudas">Crear mi primera deuda</Link>
          </Button>
        }
      >
        Aún no tienes deudas registradas.
      </EstadoVacio>
    )
  }

  return (
    <FormularioDeRegistroEnDeuda
      deudas={deudas}
      cuentasDeDinero={cuentas.data.filter(esCuentaDeDinero)}
      categoriasDeGasto={categorias.data.filter((c) => c.tipo === 'gasto')}
      bolsillos={bolsillos.data}
      deudaInicialId={props.deudaInicialId}
      accionInicial={props.accionInicial}
      onOcupado={props.onOcupado}
      onRegistrado={props.onRegistrado}
    />
  )
}

interface Valores {
  deuda_id: string
  accion: AccionDeDeuda | ''
  monto: string
  origen_id: string
  categoria_id: string
  /** Con `null` es la de hoy, aunque el formulario lleve abierto desde ayer. */
  fecha: string | null
  descripcion: string
  /** Sin definir, el sugerido; `null` es «ninguno». */
  bolsillo_id?: string | null
}

function FormularioDeRegistroEnDeuda(props: {
  deudas: Cuenta[]
  cuentasDeDinero: Cuenta[]
  categoriasDeGasto: Categoria[]
  bolsillos: components['schemas']['BolsilloLeido'][]
  deudaInicialId?: string
  accionInicial?: AccionDeDeuda
  onOcupado: (ocupado: boolean) => void
  onRegistrado: () => void
}) {
  const id = useId()
  const consultas = useQueryClient()
  const refrescarMovimientos = useRefrescarMovimientos()
  const tactil = useEsTactil()
  const [anclaDelTeclado, setAnclaDelTeclado] = useState<HTMLDivElement | null>(null)
  // Escribiendo texto manda el teclado del sistema: la digitadora le deja el sitio.
  const [escribiendoTexto, setEscribiendoTexto] = useState(false)
  const [faltaAccion, setFaltaAccion] = useState(false)
  const [faltaCategoria, setFaltaCategoria] = useState(false)
  const [faltaMonto, setFaltaMonto] = useState(false)

  const [valores, setValores] = useState<Valores>(() => {
    const preferida = [props.deudaInicialId, leerUltimaDeuda()].find((candidata) =>
      props.deudas.some((d) => d.id === candidata),
    )
    const deuda = props.deudas.find((d) => d.id === preferida) ?? props.deudas[0]
    return {
      deuda_id: deuda.id,
      accion: accionInicialDeDeuda(
        deuda.deuda?.tipo_deuda ?? 'prestamo_personal',
        props.accionInicial,
      ),
      monto: '',
      origen_id: leerUltimaCuenta(),
      categoria_id: '',
      fecha: null,
      descripcion: '',
    }
  })

  function cambiar(cambios: Partial<Valores>) {
    setValores({ ...valores, ...cambios })
  }

  const deuda = props.deudas.find((d) => d.id === valores.deuda_id) ?? props.deudas[0]
  const tipoDeDeuda = deuda.deuda?.tipo_deuda ?? 'prestamo_personal'
  const acciones = accionesDeDeuda(tipoDeDeuda)
  // Un préstamo solo admite abonos: no hay nada que elegir.
  const accion: AccionDeDeuda | '' = acciones.length === 1 ? acciones[0] : valores.accion
  const fecha = valores.fecha ?? hoy()
  const monto = montoParaAPI(valores.monto)

  // La cuenta recordada pudo haberse eliminado: entonces se usa la primera.
  const origenId = props.cuentasDeDinero.some((c) => c.id === valores.origen_id)
    ? valores.origen_id
    : (props.cuentasDeDinero[0]?.id ?? '')

  const categoriaElegida = props.categoriasDeGasto.some((c) => c.id === valores.categoria_id)
  const delGasto = props.bolsillos.filter((b) => b.categoria_id === valores.categoria_id)
  const bolsilloId =
    valores.bolsillo_id === undefined
      ? bolsilloPreseleccionado(valores.categoria_id, deuda.id, delGasto)
      : (delGasto.find((b) => b.id === valores.bolsillo_id)?.id ?? null)

  // Un abono no puede pasar de lo que se debe. Guardando no se avisa: el saldo ya puede
  // incluir lo que se está mandando.
  const esAbono = accion === 'abono'
  const saldo = esAbono ? saldoParaCampo(deuda) : null

  const registrarTransferencia = useMutation({
    mutationFn: (cuerpo: {
      cuenta_origen_id: string
      cuenta_destino_id: string
      monto: string
      fecha: string
      descripcion: string
    }) => pedir(api.POST('/transferencias', { body: cuerpo })),
    onMutate: () => props.onOcupado(true),
    onSuccess: async (_data, cuerpo) => {
      recordarCuenta(cuerpo.cuenta_origen_id)
      if (!props.deudaInicialId) recordarDeuda(cuerpo.cuenta_destino_id)
      toast.success(`Abono de ${formatearCOP(cuerpo.monto)} registrado.`)
      props.onRegistrado()
      await Promise.all([
        consultas.invalidateQueries({ queryKey: CLAVES.transferencias }),
        consultas.invalidateQueries({ queryKey: CLAVES.cuentas }),
      ])
    },
    onError: (error) => toast.error(error.message),
    onSettled: () => props.onOcupado(false),
  })

  const registrarGasto = useMutation({
    mutationFn: (cuerpo: ValoresDeMovimiento) =>
      guardarConAviso(cuerpo, () => pedir(api.POST('/movimientos', { body: cuerpo }))),
    onMutate: () => props.onOcupado(true),
    onSuccess: async (data) => {
      if (!props.deudaInicialId) recordarDeuda(data.cuenta_id)
      toast.success(`Gasto de ${formatearCOP(data.monto)} registrado.`)
      props.onRegistrado()
      await refrescarMovimientos()
    },
    onError: (error) => toast.error(error.message),
    onSettled: () => props.onOcupado(false),
  })

  const enviando = registrarTransferencia.isPending || registrarGasto.isPending
  const errorDeDeuda =
    esAbono && !enviando && Number(monto) > 0 ? errorDePago(deuda, { monto, fecha }) : null

  function guardar(evento: FormEvent) {
    evento.preventDefault()
    if (accion === '') {
      setFaltaAccion(true)
      return
    }
    if (accion === 'gasto' && !categoriaElegida) {
      setFaltaCategoria(true)
      return
    }
    if (monto === '' || Number(monto) <= 0) {
      setFaltaMonto(true)
      return
    }
    if (accion === 'abono') {
      if (errorDeDeuda || origenId === '') return
      registrarTransferencia.mutate({
        cuenta_origen_id: origenId,
        cuenta_destino_id: deuda.id,
        monto,
        fecha,
        descripcion: valores.descripcion.trim(),
      })
      return
    }
    registrarGasto.mutate({
      tipo: 'gasto',
      monto,
      cuenta_id: deuda.id,
      categoria_id: valores.categoria_id,
      fecha,
      bolsillo_id: bolsilloId,
      descripcion: valores.descripcion.trim(),
    })
  }

  const campoDeMonto = (
    // Con aire arriba: si no, el borde del monto enfocado queda cortado contra el título.
    <div className={tactil ? 'pt-2' : undefined}>
      <Label htmlFor={`${id}-monto`} className={tactil ? 'sr-only' : undefined}>
        Monto (COP)
      </Label>
      <CampoMonto
        id={`${id}-monto`}
        className={tactil ? undefined : 'text-xl font-semibold'}
        destacado={tactil}
        tecladoEn={tactil ? (escribiendoTexto ? null : anclaDelTeclado) : undefined}
        valor={valores.monto}
        onCambiar={(monto) => {
          cambiar({ monto })
          setFaltaMonto(false)
        }}
      />
      <div className={cn('mt-2 flex', tactil && 'justify-center')}>
        <Button
          type="button"
          variant="outline"
          size="sm"
          disabled={saldo === null}
          onClick={() => {
            if (saldo === null) return
            cambiar({ monto: saldo })
            setFaltaMonto(false)
          }}
        >
          Saldo actual
        </Button>
      </div>
      {faltaMonto && (
        <p className="mt-2 text-sm text-gasto" role="alert">
          Escribe un monto mayor que cero.
        </p>
      )}
      {errorDeDeuda && (
        <p className="mt-2 text-sm text-gasto" role="alert">
          {errorDeDeuda}
        </p>
      )}
    </div>
  )

  const campoDeDescripcion = (
    <div>
      <Label htmlFor={`${id}-descripcion`}>
        Descripción <span className="font-normal text-secundario">(opcional)</span>
      </Label>
      <Input
        id={`${id}-descripcion`}
        type="text"
        placeholder={esAbono ? 'Pago de la cuota' : 'Compra, suscripción…'}
        maxLength={200}
        value={valores.descripcion}
        onChange={(e) => cambiar({ descripcion: e.target.value })}
        onFocus={() => setEscribiendoTexto(true)}
        // Con retraso: que la digitadora no tape lo que se está tocando antes del clic.
        onBlur={() => setTimeout(() => setEscribiendoTexto(false), 100)}
      />
    </div>
  )

  const campoDeFecha = (
    <div className="min-w-0">
      <Label htmlFor={`${id}-fecha`}>Fecha</Label>
      <Input
        id={`${id}-fecha`}
        type="date"
        required
        value={fecha}
        onChange={(e) => cambiar({ fecha: e.target.value })}
      />
    </div>
  )

  const campos = (
    <>
      <div>
        <Label htmlFor={`${id}-deuda`}>Deuda</Label>
        <Select
          value={deuda.id}
          onValueChange={(valor) => {
            const nueva = props.deudas.find((d) => d.id === valor)
            const tipoNuevo = nueva?.deuda?.tipo_deuda ?? 'prestamo_personal'
            cambiar({
              deuda_id: valor,
              accion: accionInicialDeDeuda(tipoNuevo, props.accionInicial),
              categoria_id: '',
              bolsillo_id: undefined,
            })
            setFaltaAccion(false)
            setFaltaCategoria(false)
          }}
        >
          <SelectTrigger id={`${id}-deuda`}>
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {props.deudas.map((d) => (
              <SelectItem key={d.id} value={d.id}>
                <NombreDeCuenta cuenta={d} />
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      {acciones.length > 1 && (
        <div>
          <p className="mb-1 text-sm font-medium text-secundario">Tipo de registro</p>
          <ToggleGroup
            type="single"
            value={accion}
            aria-label="Tipo de registro"
            className="grid w-full grid-cols-2"
            onValueChange={(valor) => {
              if (!valor) return
              setFaltaAccion(false)
              setFaltaCategoria(false)
              cambiar({
                accion: valor as AccionDeDeuda,
                categoria_id: '',
                bolsillo_id: undefined,
              })
            }}
          >
            <ToggleGroupItem value="abono">Abono</ToggleGroupItem>
            <ToggleGroupItem value="gasto">Gasto</ToggleGroupItem>
          </ToggleGroup>
          {faltaAccion && accion === '' && (
            <p className="mt-2 text-sm text-gasto" role="alert">
              Elige si es abono o gasto.
            </p>
          )}
        </div>
      )}

      {accion === 'abono' &&
        (props.cuentasDeDinero.length === 0 ? (
          <EstadoVacio
            accion={
              <Button asChild variant="secondary">
                <Link to="/cuentas">Crear una cuenta</Link>
              </Button>
            }
          >
            Para registrar un abono necesitas una cuenta de dinero desde la cual pagar.
          </EstadoVacio>
        ) : (
          <>
            <div className="grid grid-cols-2 gap-3">
              <div className="min-w-0">
                <Label htmlFor={`${id}-origen`}>Pagar desde</Label>
                <Select value={origenId} onValueChange={(valor) => cambiar({ origen_id: valor })}>
                  <SelectTrigger id={`${id}-origen`}>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    {props.cuentasDeDinero.map((c) => (
                      <SelectItem key={c.id} value={c.id}>
                        <NombreDeCuenta cuenta={c} />
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              {campoDeFecha}
            </div>
            {campoDeDescripcion}
          </>
        ))}

      {accion === 'gasto' &&
        (props.categoriasDeGasto.length === 0 ? (
          <EstadoVacio
            accion={
              <Button asChild variant="secondary">
                <Link to="/categorias">Crear una categoría</Link>
              </Button>
            }
          >
            Aún no tienes categorías de gasto.
          </EstadoVacio>
        ) : (
          <>
            <div>
              <p className="mb-1 text-sm font-medium text-secundario">Categoría</p>
              <ToggleGroup
                type="single"
                value={categoriaElegida ? valores.categoria_id : ''}
                aria-label="Categoría"
                className="flex w-full flex-wrap"
                onValueChange={(valor) => {
                  if (!valor) return
                  cambiar({ categoria_id: valor, bolsillo_id: undefined })
                  setFaltaCategoria(false)
                }}
              >
                {props.categoriasDeGasto.map((categoria) => (
                  <ToggleGroupItem
                    key={categoria.id}
                    value={categoria.id}
                    className="h-auto max-w-full min-h-10 py-1.5 pr-3.5 pl-1.5 text-sm break-words whitespace-normal"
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
            {campoDeFecha}
            {delGasto.length > 0 && (
              <SelectorDeBolsillo
                id={`${id}-bolsillo`}
                etiqueta="Descontar de"
                bolsillos={delGasto}
                valor={bolsilloId ?? null}
                onCambiar={(bolsillo_id) => cambiar({ bolsillo_id })}
              />
            )}
            {campoDeDescripcion}
          </>
        ))}
    </>
  )

  const textoDelBoton = enviando
    ? 'Guardando…'
    : accion === 'abono'
      ? 'Registrar abono'
      : accion === 'gasto'
        ? 'Registrar gasto'
        : 'Registrar en deuda'
  const deshabilitado =
    enviando ||
    (accion === 'abono' && props.cuentasDeDinero.length === 0) ||
    (accion === 'gasto' && props.categoriasDeGasto.length === 0)

  const boton = (
    <Button className="w-full" type="submit" disabled={deshabilitado}>
      {textoDelBoton}
    </Button>
  )

  if (tactil) {
    return (
      <form onSubmit={guardar} className="flex min-h-0 flex-1 flex-col gap-3">
        {campoDeMonto}
        <div className="min-h-24 flex-1 space-y-4 overflow-y-auto px-1 py-1">{campos}</div>
        <div ref={setAnclaDelTeclado} className="empty:hidden" />
        {boton}
      </form>
    )
  }

  return (
    <form onSubmit={guardar} className="space-y-4">
      {campoDeMonto}
      {campos}
      {boton}
    </form>
  )
}
