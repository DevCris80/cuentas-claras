import {
  type ChangeEvent,
  type ClipboardEvent,
  type FocusEvent,
  type KeyboardEvent,
  use,
  useEffect,
  useRef,
  useState,
} from 'react'
import { createPortal } from 'react-dom'

import {
  cursorTrasFormatearExpresion,
  expresionExcedeMaximo,
  formatearExpresionAlEscribir,
  pulsarTecla,
  resolverMonto,
  type Tecla,
  textoDeOperacion,
  tieneOperacion,
} from '../lib/calculadora'
import { AnclaDelTeclado, useEsTactil } from '../lib/pantalla'
import { cn } from '../lib/utilidades'
import { Digitadora } from './Digitadora'
import { Button } from './ui/button'
import { Input } from './ui/input'

/** Un teclado físico conectado a una pantalla táctil escribe como la digitadora. */
const TECLAS_FISICAS: Partial<Record<string, Tecla>> = {
  '+': '+',
  '-': '−',
  '*': '×',
  x: '×',
  X: '×',
  '/': '÷',
  ',': ',',
  Backspace: 'borrar',
}

/**
 * Campo para escribir montos en COP: pone el punto de miles mientras se escribe, admite dos
 * decimales con coma e ignora el punto tecleado. Nunca un `type="number"`. Acepta operaciones
 * (`12.000+3.500`) y hacia fuera entrega solo el resultado. En pantallas táctiles se escribe
 * con la `Digitadora` en vez del teclado del sistema.
 * Las reglas están en `docs/diseno.md`, «Números y montos».
 */
export function CampoMonto(props: {
  id: string
  valor: string
  onCambiar: (valor: string) => void
  className?: string
  placeholder?: string
  required?: boolean
  /** Solo el saldo inicial de una cuenta puede ser negativo. */
  permitirNegativo?: boolean
  /** El monto en grande y centrado, como encabezado de la pantalla de registro. */
  destacado?: boolean
  /**
   * Dónde dejar la digitadora siempre a la vista; `null` la esconde un momento. Sin definir,
   * aparece al tocar el campo.
   */
  tecladoEn?: HTMLElement | null
}) {
  const opciones = { permitirNegativo: props.permitirNegativo ?? false }
  const tactil = useEsTactil()
  const anclaDelPanel = use(AnclaDelTeclado)
  const fija = props.tecladoEn !== undefined
  const ancla = fija
    ? props.tecladoEn
    : anclaDelPanel === undefined
      ? document.body
      : anclaDelPanel

  const campo = useRef<HTMLInputElement>(null)
  const teclado = useRef<HTMLDivElement>(null)
  const [abierto, setAbierto] = useState(false)

  // Lo escrito (quizá una operación) y el monto que se entregó por ello. Si el valor deja de
  // ser ese, lo cambiaron desde fuera («Saldo actual», un formulario nuevo).
  const [estado, setEstado] = useState({ expresion: props.valor, emitido: props.valor })
  if (props.valor !== estado.emitido) {
    setEstado({ expresion: props.valor, emitido: props.valor })
  }
  const { expresion } = estado
  const enOperacion = tieneOperacion(expresion)
  const { resultado, error } = resolverMonto(expresion, opciones)
  const operacion = textoDeOperacion(expresion)
  // Una vez hubo operación, su renglón se queda: si desapareciera al salir del campo, el
  // botón que se está tocando se movería.
  const [huboOperacion, setHuboOperacion] = useState(false)
  if (!huboOperacion && tieneOperacion(expresion)) setHuboOperacion(true)

  function escribir(siguiente: string) {
    const emitido = resolverMonto(siguiente, opciones).monto
    setEstado({ expresion: siguiente, emitido })
    if (emitido !== props.valor) props.onCambiar(emitido)
  }

  /** Deja solo el resultado, si la operación sirve. */
  function colapsar() {
    setEstado((actual) => {
      const resuelto = resolverMonto(actual.expresion, opciones)
      if (resuelto.error || !tieneOperacion(actual.expresion)) return actual
      return { expresion: resuelto.monto, emitido: resuelto.monto }
    })
  }

  function pulsar(tecla: Tecla) {
    const siguiente = pulsarTecla(expresion, tecla, opciones)
    if (siguiente !== expresion) escribir(siguiente)
  }

  function cambiar(evento: ChangeEvent<HTMLInputElement>) {
    const elemento = evento.target
    const texto = elemento.value
    const cursor = elemento.selectionStart ?? texto.length
    const formateado = formatearExpresionAlEscribir(texto, opciones)
    // La API rechaza un monto mayor que MONTO_MAXIMO: se queda lo que ya había.
    const rechazado = expresionExcedeMaximo(formateado)
    const siguiente = rechazado ? expresion : formateado
    const visible = resolverMonto(siguiente, opciones).resultado
    // Si React recibe el mismo valor no vuelve a pintar el campo, así que se corrige el
    // texto tecleado aquí: un punto de más no debe quedarse en pantalla.
    if (texto !== visible) {
      const { inputType, data } = evento.nativeEvent as InputEvent
      const posicion = rechazado
        ? Math.max(0, cursor - (texto.length - visible.length))
        : cursorTrasFormatearExpresion(texto, cursor, visible, opciones, {
            tipo: inputType,
            dato: data,
          })
      elemento.value = visible
      // Cambiar el texto manda el cursor al final: se devuelve a su sitio.
      elemento.setSelectionRange(posicion, posicion)
    }
    if (siguiente !== expresion) escribir(siguiente)
  }

  function todoSeleccionado(): boolean {
    const el = campo.current
    return (
      el !== null &&
      texto.length > 0 &&
      el.selectionStart === 0 &&
      el.selectionEnd === texto.length
    )
  }

  function alPulsarTeclaFisica(evento: KeyboardEvent) {
    if (evento.key === 'Enter') return colapsar()
    if ((!tactil && !enOperacion) || evento.ctrlKey || evento.metaKey || evento.altKey) return
    const seleccionado = todoSeleccionado()
    if ((evento.key === 'Backspace' || evento.key === 'Delete') && seleccionado) {
      evento.preventDefault()
      pulsar('limpiar')
      return
    }
    if (evento.key === 'Delete') {
      evento.preventDefault()
      return
    }
    const tecla = /^\d$/.test(evento.key) ? (evento.key as Tecla) : TECLAS_FISICAS[evento.key]
    if (tecla) {
      evento.preventDefault()
      if (seleccionado && tecla !== 'borrar' && /^\d$|,$/.test(tecla)) {
        const inicial = formatearExpresionAlEscribir(tecla, opciones)
        if (!expresionExcedeMaximo(inicial)) escribir(inicial)
        return
      }
      pulsar(tecla)
      return
    }
    if (evento.key.length === 1) evento.preventDefault()
  }

  function alPegar(evento: ClipboardEvent<HTMLInputElement>) {
    if (!tactil && !enOperacion) return
    evento.preventDefault()
    const pegado = evento.clipboardData.getData('text')
    const base = todoSeleccionado() || !enOperacion ? pegado : `${expresion}${pegado}`
    const siguiente = formatearExpresionAlEscribir(base, opciones)
    if (siguiente !== '' && !expresionExcedeMaximo(siguiente)) escribir(siguiente)
  }

  function alCortar() {
    if ((!tactil && !enOperacion) || !todoSeleccionado()) return
    setTimeout(() => pulsar('limpiar'), 0)
  }

  function cerrar() {
    setAbierto(false)
    colapsar()
  }

  /** El foco sale del campo o de la digitadora. */
  function alSalir(evento: FocusEvent) {
    if (!tactil) return colapsar()
    const dentro = (nodo: Node | null) =>
      nodo !== null && (nodo === campo.current || (teclado.current?.contains(nodo) ?? false))
    if (dentro(evento.relatedTarget)) return
    // Un toque en «Guardar» quita el foco antes de que llegue su clic: si la digitadora se
    // fuera ya, el botón se movería y el toque se perdería.
    setTimeout(() => {
      if (!dentro(document.activeElement)) cerrar()
    }, 100)
  }

  // Con una operación que no sirve, el formulario no se envía.
  useEffect(() => {
    campo.current?.setCustomValidity(error ?? '')
  }, [error])

  // Al guardar queda solo el resultado.
  useEffect(() => {
    const formulario = campo.current?.form
    formulario?.addEventListener('submit', colapsar)
    return () => formulario?.removeEventListener('submit', colapsar)
  })

  const conDigitadora = tactil && (fija || abierto) && Boolean(ancla)
  const enElCuerpo = ancla === document.body

  // La digitadora que se abre al tocar no debe tapar el campo.
  useEffect(() => {
    const elemento = campo.current
    if (!conDigitadora || fija || !elemento) return
    const alto = `${teclado.current?.offsetHeight ?? 0}px`
    // Fija sobre la pantalla necesita sitio para poder desplazar lo que queda debajo.
    if (enElCuerpo) {
      document.body.style.paddingBottom = alto
      elemento.style.scrollMarginBottom = alto
    }
    elemento.scrollIntoView({ block: 'nearest' })
    return () => {
      document.body.style.paddingBottom = ''
      elemento.style.scrollMarginBottom = ''
    }
  }, [conDigitadora, fija, enElCuerpo])

  const texto = resultado
  // Bajo el campo: en PC y en la pantalla de registro, la operación. Con la digitadora
  // que se abre al tocar, la operación va en su encabezado.
  const renglon = !tactil || fija ? operacion : null

  const entrada = (
    <Input
      ref={campo}
      id={props.id}
      className={cn(
        'tabular-nums',
        props.destacado &&
          'h-auto w-auto max-w-[80%] border-0 bg-transparent px-0 py-0 text-center font-semibold tracking-tight shadow-none',
        props.destacado && (texto.length > 11 ? 'text-3xl' : 'text-5xl'),
        props.className,
      )}
      style={
        props.destacado ? { width: `calc(${Math.max(1, texto.length)}ch + 0.25rem)` } : undefined
      }
      type="text"
      inputMode={tactil ? 'none' : 'decimal'}
      autoComplete="off"
      placeholder={props.placeholder ?? '0'}
      required={props.required}
      value={texto}
      onChange={cambiar}
      onKeyDown={alPulsarTeclaFisica}
      onPaste={alPegar}
      onCut={alCortar}
      onFocus={() => setAbierto(true)}
      onClick={() => setAbierto(true)}
      onBlur={alSalir}
    />
  )

  const encabezado = (
    <div className="flex items-center gap-3">
      <div aria-live="polite" className="min-w-0 flex-1 text-center tabular-nums">
        <p className="truncate text-3xl font-semibold tracking-tight">{resultado || '0'}</p>
        <p className={cn('min-h-5 truncate text-sm', error ? 'text-gasto' : 'text-secundario')}>
          {error ?? operacion}
        </p>
      </div>
      <Button
        type="button"
        size="sm"
        onClick={() => {
          cerrar()
          campo.current?.blur()
        }}
      >
        Listo
      </Button>
    </div>
  )

  return (
    <>
      {props.destacado ? (
        <div className="flex items-baseline justify-center gap-2">
          {entrada}
          <span aria-hidden="true" className="text-xl font-semibold text-secundario">
            COP
          </span>
        </div>
      ) : (
        entrada
      )}
      {huboOperacion && renglon !== null && (
        <p
          aria-live="polite"
          className={cn(
            'mt-1 min-h-5 text-sm break-words text-secundario tabular-nums',
            props.destacado && 'text-center',
          )}
        >
          {renglon}
        </p>
      )}
      {/* Con la digitadora abierta sobre el campo, el error ya se ve en ella. */}
      {error && !(conDigitadora && !fija) && (
        <p
          role="alert"
          className={cn('mt-2 text-sm text-gasto', props.destacado && 'text-center')}
        >
          {error}
        </p>
      )}
      {conDigitadora &&
        ancla &&
        createPortal(
          <Digitadora
            ref={teclado}
            onPulsar={pulsar}
            onSalir={alSalir}
            encabezado={fija ? undefined : encabezado}
            className={cn(
              !fija &&
                'border-t border-borde px-4 pt-3 pb-[calc(env(safe-area-inset-bottom)+0.75rem)]',
              !fija &&
                enElCuerpo &&
                'fixed inset-x-0 bottom-0 z-50 mx-auto max-w-md rounded-t-3xl shadow-flotante',
            )}
          />,
          ancla,
        )}
    </>
  )
}
