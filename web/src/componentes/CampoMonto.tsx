import { type ChangeEvent } from 'react'

import { formatearMontoAlEscribir, montoExcedeMaximo } from '../lib/dinero'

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
    const siguiente = formatearMontoAlEscribir(evento.target.value, {
      permitirNegativo: props.permitirNegativo ?? false,
    })
    // La API rechaza un monto mayor que MONTO_MAXIMO: se queda lo que ya había.
    const visible = montoExcedeMaximo(siguiente) ? props.valor : siguiente
    // Si React recibe el mismo valor no vuelve a pintar el campo, así que se corrige el
    // texto tecleado aquí: un punto de más no debe quedarse en pantalla.
    if (evento.target.value !== visible) {
      evento.target.value = visible
    }
    if (visible !== props.valor) {
      props.onCambiar(visible)
    }
  }

  return (
    <input
      id={props.id}
      className={['campo tabular-nums', props.className].filter(Boolean).join(' ')}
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
