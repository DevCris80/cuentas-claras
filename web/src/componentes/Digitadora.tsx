import { Delete } from 'lucide-react'
import { type FocusEvent, type ReactNode, type Ref, useEffect, useRef } from 'react'

import type { Operador, Tecla } from '@/lib/calculadora'
import { cn } from '@/lib/utilidades'
import { Button } from './ui/button'

/** Las teclas por filas, con un signo en la última columna de cada una. */
const TECLAS: Tecla[] = [
  ...(['1', '2', '3', '÷'] as const),
  ...(['4', '5', '6', '×'] as const),
  ...(['7', '8', '9', '−'] as const),
  ...([',', '0', 'borrar', '+'] as const),
]

const SIGNOS: Record<Operador, string> = {
  '÷': 'Dividir',
  '×': 'Multiplicar',
  '−': 'Restar',
  '+': 'Sumar',
}

function nombreDe(tecla: Tecla): string | undefined {
  if (tecla === ',') return 'Coma decimal'
  if (tecla === 'borrar') return 'Borrar'
  return SIGNOS[tecla as Operador]
}

/** Cuánto hay que mantener oprimido «borrar» para que se borre todo. */
const PULSACION_LARGA_MS = 500

/** El teclado propio de los montos en pantallas táctiles. */
export function Digitadora({
  ref,
  ...props
}: {
  ref: Ref<HTMLDivElement>
  onPulsar: (tecla: Tecla) => void
  onSalir: (evento: FocusEvent) => void
  /** Encima de las teclas: el resultado en grande, cuando el campo no lo muestra ya así. */
  encabezado?: ReactNode
  className?: string
}) {
  const espera = useRef<ReturnType<typeof setTimeout>>(undefined)
  // Al soltar tras una pulsación larga llega un clic que ya no debe borrar nada.
  const yaLimpio = useRef(false)
  const soltar = () => clearTimeout(espera.current)
  useEffect(() => soltar, [])

  const oprimirBorrar = {
    onPointerDown: () => {
      soltar()
      yaLimpio.current = false
      espera.current = setTimeout(() => {
        yaLimpio.current = true
        props.onPulsar('limpiar')
      }, PULSACION_LARGA_MS)
    },
    onPointerUp: soltar,
    onPointerLeave: soltar,
    onPointerCancel: soltar,
    // En Android mantener oprimido abre el menú contextual.
    onContextMenu: (evento: { preventDefault: () => void }) => evento.preventDefault(),
  }

  return (
    <div
      ref={ref}
      role="group"
      aria-label="Teclado de montos"
      // Arrastrar sobre las teclas no debe cerrar el drawer.
      data-vaul-no-drag
      // Tocar una tecla no le quita el foco al campo.
      // En pantallas táctiles los eventos de mouse llegan después del toque.
      onPointerDown={(evento) => evento.preventDefault()}
      onMouseDown={(evento) => evento.preventDefault()}
      onBlur={props.onSalir}
      className={cn('w-full space-y-2 bg-tarjeta', props.className)}
    >
      {props.encabezado}
      <div className="grid grid-cols-4 gap-2">
        {TECLAS.map((tecla) => (
          <Button
            key={tecla}
            type="button"
            variant={tecla in SIGNOS ? 'outline' : 'secondary'}
            className="h-12 touch-manipulation select-none rounded-2xl px-0 text-xl [@media(max-height:40rem)]:h-10"
            aria-label={nombreDe(tecla)}
            {...(tecla === 'borrar' ? oprimirBorrar : {})}
            onClick={() => {
              if (tecla === 'borrar' && yaLimpio.current) {
                yaLimpio.current = false
                return
              }
              props.onPulsar(tecla)
            }}
          >
            {tecla === 'borrar' ? <Delete className="size-5" aria-hidden="true" /> : tecla}
          </Button>
        ))}
      </div>
    </div>
  )
}
