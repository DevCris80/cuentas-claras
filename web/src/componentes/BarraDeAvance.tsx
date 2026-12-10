import { cn } from '../lib/utilidades'

/** Barra de un porcentaje. Repite lo que ya dice el texto: se oculta a los lectores de pantalla. */
export function BarraDeAvance(props: { porcentaje: number; className?: string; color?: string }) {
  return (
    <div aria-hidden="true" className="h-2 overflow-hidden rounded-full bg-hover">
      <div
        className={cn('h-full rounded-full', props.className)}
        style={{
          width: `${Math.min(Math.max(props.porcentaje, 0), 100)}%`,
          backgroundColor: props.color,
        }}
      />
    </div>
  )
}
