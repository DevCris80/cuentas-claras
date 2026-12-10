import { ATAJOS, type Periodo } from '../lib/periodos'
import { ToggleGroup, ToggleGroupItem } from './ui/toggle-group'

/** Los atajos de período. `elegido` es el nombre del activo, o `''` si no es ninguno. */
export function SelectorDePeriodo(props: {
  elegido: string
  etiqueta: string
  onElegir: (periodo: Periodo, nombre: string) => void
  /** Si se pasa, tocar el atajo activo lo suelta. */
  onQuitar?: () => void
}) {
  return (
    <ToggleGroup
      type="single"
      value={props.elegido}
      aria-label={props.etiqueta}
      className="grid w-full grid-cols-3"
      onValueChange={(nombre) => {
        const atajo = ATAJOS.find((opcion) => opcion.nombre === nombre)
        if (atajo) props.onElegir(atajo.periodo(), atajo.nombre)
        else props.onQuitar?.()
      }}
    >
      {ATAJOS.map((atajo) => (
        <ToggleGroupItem key={atajo.nombre} value={atajo.nombre} className="px-2">
          {atajo.nombre}
        </ToggleGroupItem>
      ))}
    </ToggleGroup>
  )
}
