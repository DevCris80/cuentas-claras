import { type ChangeEvent } from 'react'

import {
  cursorTrasFormatear,
  formatearMontoAlEscribir,
  montoExcedeMaximo,
} from '../lib/dinero'
import { Input } from './ui/input'

/**
 * Campo de texto para escribir montos en COP: pone el punto de miles mientras se escribe,
 * admite dos decimales con coma e ignora el punto tecleado. Nunca un `type="number"`.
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
}) {
  function cambiar(evento: ChangeEvent<HTMLInputElement>) {
    const campo = evento.target
    const texto = campo.value
    const cursor = campo.selectionStart ?? texto.length
    const siguiente = formatearMontoAlEscribir(texto, {
      permitirNegativo: props.permitirNegativo ?? false,
    })
    // La API rechaza un monto mayor que MONTO_MAXIMO: se queda lo que ya había.
    const rechazado = montoExcedeMaximo(siguiente)
    const visible = rechazado ? props.valor : siguiente
    // Si React recibe el mismo valor no vuelve a pintar el campo, así que se corrige el
    // texto tecleado aquí: un punto de más no debe quedarse en pantalla.
    if (texto !== visible) {
      const { inputType, data } = evento.nativeEvent as InputEvent
      const posicion = rechazado
        ? Math.max(0, cursor - (texto.length - visible.length))
        : cursorTrasFormatear(texto, cursor, visible, { tipo: inputType, dato: data })
      campo.value = visible
      // Cambiar el texto manda el cursor al final: se devuelve a su sitio.
      campo.setSelectionRange(posicion, posicion)
    }
    if (visible !== props.valor) {
      props.onCambiar(visible)
    }
  }

  return (
    <Input
      id={props.id}
      className={['tabular-nums', props.className].filter(Boolean).join(' ')}
      type="text"
      inputMode="decimal"
      autoComplete="off"
      placeholder={props.placeholder ?? '0'}
      required={props.required}
      value={props.valor}
      onChange={cambiar}
    />
  )
}
