import { useMutation } from '@tanstack/react-query'
import { type FormEvent, useId, useState } from 'react'
import { Link } from 'react-router'
import { toast } from 'sonner'

import type { components } from '@/api/schema'
import { api, pedir } from '@/lib/api'
import { bolsilloPreseleccionado } from '@/lib/bolsillos'
import { useBolsillos } from '@/lib/consultas'
import { errorDePago, saldoParaCampo } from '@/lib/deudas'
import { formatearCOP, montoParaAPI } from '@/lib/dinero'
import { hoy } from '@/lib/fechas'
import {
  guardarConAviso,
  leerUltimaCuenta,
  recordarCuenta,
  TIPOS_DE_MOVIMIENTO,
  type Tipo,
  useRefrescarMovimientos,
  type ValoresDeMovimiento,
} from '@/lib/movimientos'
import { cn } from '@/lib/utilidades'
import { useEsTactil } from '@/lib/pantalla'
import { CampoMonto } from './CampoMonto'
import { EstadoVacio } from './EstadoVacio'
import { NombreDeCuenta, IconoSuelto, PuntoDeColor } from './Paleta'
import { Button } from './ui/button'
import { Input } from './ui/input'
import { Label } from './ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from './ui/select'
import { ToggleGroup, ToggleGroupItem } from './ui/toggle-group'

type Cuenta = components['schemas']['CuentaConSaldo']
type Categoria = components['schemas']['CategoriaLeida']
/** Con `fecha: null` es la de hoy, aunque el formulario lleve abierto desde ayer. */
type ValoresIniciales = Omit<ValoresDeMovimiento, 'fecha' | 'tipo'> & {
  fecha: string | null
  /** `''` es «sin elegir»: el alta obliga a escoger entre gasto e ingreso. */
  tipo: Tipo | ''
}

export type Prellenado = Pick<
  ValoresIniciales,
  'cuenta_id' | 'monto' | 'descripcion' | 'cuota_de_manejo_del_corte'
>

/**
 * El registro rápido: pensado para anotar un gasto en efectivo con pocos toques. Lo usan
 * la pantalla de Movimientos y el botón «+» de la navegación (`RegistroDeMovimiento`).
 */
export function RegistroRapido({
  cuentas,
  categorias,
  prellenado,
  onRegistrado,
}: {
  cuentas: Cuenta[]
  categorias: Categoria[]
  prellenado?: Prellenado
  onRegistrado?: () => void
}) {
  const refrescar = useRefrescarMovimientos()
  const [inicial, setInicial] = useState<ValoresIniciales>(() => ({
    // Sin tipo por defecto: que quien registra vea qué está haciendo. La cuota de manejo
    // (prellenada) es siempre un gasto.
    tipo: prellenado ? 'gasto' : '',
    monto: '',
    cuenta_id: leerUltimaCuenta(),
    // La cuota de manejo llega en «Servicios», que se puede cambiar; si ya no existe, se elige.
    categoria_id:
      (prellenado?.cuota_de_manejo_del_corte &&
        categorias.find((c) => c.tipo === 'gasto' && c.nombre === 'Servicios')?.id) ||
      '',
    fecha: null,
    descripcion: '',
    ...prellenado,
  }))
  // Cada registro guardado vuelve a montar el formulario con sus nuevos valores iniciales.
  const [registrados, setRegistrados] = useState(0)

  const registrar = useMutation({
    mutationFn: (valores: ValoresDeMovimiento) =>
      guardarConAviso(valores, () =>
        pedir(api.POST('/movimientos', { body: valores })),
      ),
    onSuccess: async (data, valores) => {
      // Con la cuenta ya puesta no la eligió el usuario: no se recuerda.
      if (!prellenado) recordarCuenta(valores.cuenta_id)
      toast.success(
        `${data.tipo === 'gasto' ? 'Gasto' : 'Ingreso'} de ${formatearCOP(data.monto)} registrado.`,
      )
      // Se conserva todo menos el monto y la descripción: lo siguiente suele ser parecido.
      const fecha = valores.fecha === hoy() ? null : valores.fecha
      // El Bolsillo vuelve a preseleccionarse solo; recargar se elige cada vez.
      // El tipo y la categoría vuelven a pedirse: cada registro es una elección explícita.
      setInicial({
        ...valores,
        fecha,
        tipo: prellenado ? 'gasto' : '',
        categoria_id: '',
        monto: '',
        descripcion: '',
        bolsillo_id: undefined,
        recarga_bolsillo_id: undefined,
        cuota_de_manejo_del_corte: undefined,
      })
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

/**
 * Formulario compartido por registrar y editar. Con `onCancelar` es el de editar
 * (Cancelar / Guardar); sin él, el de registro rápido, con un solo botón ancho y, en
 * pantallas táctiles, a pantalla completa: monto arriba, datos en medio y la digitadora
 * fija abajo. Espera al menos una `Cuenta`.
 */
export function FormularioDeMovimiento(props: {
  inicial: ValoresIniciales
  cuentas: Cuenta[]
  categorias: Categoria[]
  enviando: boolean
  onGuardar: (valores: ValoresDeMovimiento) => void
  onCancelar?: () => void
}) {
  const id = useId()
  const [valores, setValores] = useState(props.inicial)
  const [faltaTipo, setFaltaTipo] = useState(false)
  const [faltaCategoria, setFaltaCategoria] = useState(false)
  const [faltaMonto, setFaltaMonto] = useState(false)
  const tactil = useEsTactil()
  const pantallaCompleta = tactil && !props.onCancelar
  const [anclaDelTeclado, setAnclaDelTeclado] = useState<HTMLDivElement | null>(null)
  // Escribiendo texto manda el teclado del sistema: la digitadora le deja el sitio.
  const [escribiendoTexto, setEscribiendoTexto] = useState(false)

  // La cuenta recordada pudo haberse eliminado: entonces se usa la primera.
  const cuentaId = props.cuentas.some((c) => c.id === valores.cuenta_id)
    ? valores.cuenta_id
    : (props.cuentas[0]?.id ?? '')
  const fecha = valores.fecha ?? hoy()
  const delTipo = valores.tipo ? props.categorias.filter((c) => c.tipo === valores.tipo) : []
  const categoriaElegida = delTipo.some((c) => c.id === valores.categoria_id)
  const bolsillos = useBolsillos()
  const delGasto =
    valores.tipo === 'gasto'
      ? (bolsillos.data?.filter((b) => b.categoria_id === valores.categoria_id) ?? [])
      : []
  // Sin elegir a mano, el sugerido por la Cuenta. Sin la lista cargada no se toca: mandar
  // «ninguno» al editar borraría el vínculo.
  const bolsilloId = !bolsillos.data
    ? valores.bolsillo_id
    : valores.bolsillo_id === undefined
      ? bolsilloPreseleccionado(valores.categoria_id, cuentaId, delGasto)
      : (delGasto.find((b) => b.id === valores.bolsillo_id)?.id ?? null)

  // Al editar no se elige: la recarga sigue al ingreso que la originó.
  const recargables = valores.tipo === 'ingreso' && !props.onCancelar ? (bolsillos.data ?? []) : []
  const recargaId = recargables.find((b) => b.id === valores.recarga_bolsillo_id)?.id

  // La cuota de manejo siempre es un gasto de su tarjeta.
  const esCuota = valores.cuota_de_manejo_del_corte !== undefined

  function cambiar(cambios: Partial<ValoresIniciales>) {
    setValores({ ...valores, ...cambios })
  }

  const cuenta = props.cuentas.find((c) => c.id === cuentaId)
  // Al editar, lo que este movimiento ya le hizo al saldo de la cuenta.
  const { inicial } = props
  const anterior =
    props.onCancelar && inicial.fecha && inicial.cuenta_id === cuentaId
      ? {
          efecto: `${inicial.tipo === 'ingreso' ? '' : '-'}${montoParaAPI(inicial.monto)}`,
          fecha: inicial.fecha,
        }
      : undefined
  // En una Deuda solo un ingreso es un pago: un gasto no trae lo que se debe.
  const sinSaldo = cuenta?.tipo === 'deuda' && valores.tipo !== 'ingreso'
  const saldo = cuenta && !sinSaldo ? saldoParaCampo(cuenta, anterior) : null
  // Un ingreso en una Deuda es un pago: no puede pasar de lo que se debe. Guardando no se
  // avisa: el saldo ya puede incluir lo que se está mandando.
  const monto = montoParaAPI(valores.monto)
  const errorDeDeuda =
    valores.tipo === 'ingreso' && cuenta && !props.enviando && Number(monto) > 0
      ? errorDePago(cuenta, { monto, fecha }, anterior)
      : null

  function guardar(evento: FormEvent) {
    evento.preventDefault()
    if (!valores.tipo) {
      setFaltaTipo(true)
      return
    }
    if (!categoriaElegida) {
      setFaltaCategoria(true)
      return
    }
    if (monto === '' || Number(monto) <= 0) {
      setFaltaMonto(true)
      return
    }
    if (errorDeDeuda) return
    props.onGuardar({
      ...valores,
      tipo: valores.tipo,
      monto,
      fecha,
      cuenta_id: cuentaId,
      bolsillo_id: bolsilloId,
      recarga_bolsillo_id: recargaId,
      descripcion: valores.descripcion.trim(),
    })
  }

  const campoDeTipo = !esCuota && !(props.onCancelar && cuenta?.tipo === 'deuda' && props.inicial.tipo === 'gasto') && (
    <div>
      <p className="mb-1 text-sm font-medium text-secundario">Tipo de movimiento</p>
      <ToggleGroup
        type="single"
        value={valores.tipo}
        aria-label="Tipo de movimiento"
        className="grid w-full grid-cols-2"
        onValueChange={(valor) => {
          if (!valor) return
          setFaltaTipo(false)
          // Las categorías son de un solo tipo: al cambiarlo hay que volver a elegir.
          cambiar({
            tipo: valor as Tipo,
            categoria_id: '',
            bolsillo_id: undefined,
            recarga_bolsillo_id: undefined,
          })
        }}
      >
        {TIPOS_DE_MOVIMIENTO.map(({ tipo, nombre }) => (
          <ToggleGroupItem key={tipo} value={tipo}>
            {nombre}
          </ToggleGroupItem>
        ))}
      </ToggleGroup>
      {faltaTipo && !valores.tipo && (
        <p className="mt-2 text-sm text-gasto" role="alert">
          Elige si es gasto o ingreso.
        </p>
      )}
    </div>
  )

  const campoDeMonto = (
    // Con aire arriba: si no, el borde del monto enfocado queda cortado contra el título.
    <div className={pantallaCompleta ? 'pt-2' : undefined}>
      <Label htmlFor={`${id}-monto`} className={pantallaCompleta ? 'sr-only' : undefined}>
        Monto (COP)
      </Label>
      <CampoMonto
        id={`${id}-monto`}
        className={pantallaCompleta ? undefined : 'text-xl font-semibold'}
        destacado={pantallaCompleta}
        tecladoEn={
          pantallaCompleta ? (escribiendoTexto ? null : anclaDelTeclado) : undefined
        }
        valor={valores.monto}
        onCambiar={(monto) => {
          cambiar({ monto })
          setFaltaMonto(false)
        }}
      />
      {/* Junto al monto, como una etiqueta: escribe el saldo sin tener que teclearlo. */}
      <div className={cn('mt-2 flex', pantallaCompleta && 'justify-center')}>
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

  const demasCampos = (
    <>
      {valores.tipo === '' ? null : delTipo.length === 0 ? (
        <EstadoVacio
          accion={
            <Button asChild variant="secondary">
              <Link to="/categorias">Crear una categoría</Link>
            </Button>
          }
        >
          Aún no tienes categorías de {valores.tipo}.
        </EstadoVacio>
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
              cambiar({ categoria_id: valor, bolsillo_id: undefined })
              setFaltaCategoria(false)
            }}
          >
            {delTipo.map((categoria) => (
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
      )}

      <div className="grid grid-cols-2 gap-3">
        <div className="min-w-0">
          <Label htmlFor={`${id}-cuenta`}>Cuenta</Label>
          <Select
            value={cuentaId}
            disabled={esCuota}
            onValueChange={(valor) => cambiar({ cuenta_id: valor })}
          >
            <SelectTrigger id={`${id}-cuenta`}>
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {props.cuentas.map((cuenta) => (
                <SelectItem key={cuenta.id} value={cuenta.id}>
                  <NombreDeCuenta cuenta={cuenta} />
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
            value={fecha}
            onChange={(e) => cambiar({ fecha: e.target.value })}
          />
        </div>
      </div>

      {delGasto.length > 0 && (
        <SelectorDeBolsillo
          id={`${id}-bolsillo`}
          etiqueta="Descontar de"
          bolsillos={delGasto}
          valor={bolsilloId ?? null}
          onCambiar={(bolsillo_id) => cambiar({ bolsillo_id })}
        />
      )}

      {recargables.length > 0 && (
        <SelectorDeBolsillo
          id={`${id}-recarga`}
          etiqueta="Recargar bolsillo"
          bolsillos={recargables}
          valor={recargaId ?? null}
          onCambiar={(bolsillo) => cambiar({ recarga_bolsillo_id: bolsillo ?? undefined })}
        />
      )}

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
          onFocus={() => setEscribiendoTexto(true)}
          // Con retraso: que la digitadora no tape lo que se está tocando antes del clic.
          onBlur={() => setTimeout(() => setEscribiendoTexto(false), 100)}
        />
      </div>
    </>
  )

  const botones = props.onCancelar ? (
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
    <Button
      className="w-full"
      type="submit"
      disabled={props.enviando || (valores.tipo !== '' && delTipo.length === 0)}
    >
      {props.enviando
        ? 'Guardando…'
        : valores.tipo
          ? `Registrar ${valores.tipo}`
          : 'Registrar movimiento'}
    </Button>
  )

  if (pantallaCompleta) {
    return (
      <form onSubmit={guardar} className="flex min-h-0 flex-1 flex-col gap-3">
        {campoDeMonto}
        <div className="min-h-24 flex-1 space-y-4 overflow-y-auto px-1 py-1">
          {campoDeTipo}
          {demasCampos}
        </div>
        <div ref={setAnclaDelTeclado} className="empty:hidden" />
        {botones}
      </form>
    )
  }

  return (
    <form onSubmit={guardar} className="space-y-4">
      {campoDeTipo}
      {campoDeMonto}
      {demasCampos}
      {botones}
    </form>
  )
}

export function SelectorDeBolsillo(props: {
  id: string
  etiqueta: string
  bolsillos: components['schemas']['BolsilloLeido'][]
  valor: string | null
  onCambiar: (bolsilloId: string | null) => void
}) {
  return (
    <div>
      <Label htmlFor={props.id}>{props.etiqueta}</Label>
      <Select
        value={props.valor ?? 'ninguno'}
        onValueChange={(valor) => props.onCambiar(valor === 'ninguno' ? null : valor)}
      >
        <SelectTrigger id={props.id}>
          <SelectValue />
        </SelectTrigger>
        <SelectContent>
          <SelectItem value="ninguno">Ninguno</SelectItem>
          {props.bolsillos.map((bolsillo) => (
            <SelectItem key={bolsillo.id} value={bolsillo.id}>
              <span className="flex min-w-0 items-center gap-2">
                <PuntoDeColor color={bolsillo.color} className="size-3" />
                <span className="truncate">{bolsillo.nombre}</span>
              </span>
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
    </div>
  )
}
