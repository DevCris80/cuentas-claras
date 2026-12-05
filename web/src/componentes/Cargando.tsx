import { cn } from '@/lib/utilidades'
import { Card } from './ui/card'
import { Skeleton } from './ui/skeleton'

/** Anchos distintos por fila, para que el esqueleto no se vea como una tabla vacía. */
const ANCHOS = ['w-2/5', 'w-3/5', 'w-1/3', 'w-1/2']

/** Esqueleto de una lista de filas con ícono, título, detalle y monto. */
function Filas({ cantidad }: { cantidad: number }) {
  return (
    <Card className="overflow-hidden p-0">
      <ul className="divide-y divide-borde">
        {ANCHOS.slice(0, cantidad).map((ancho) => (
          <li key={ancho} className="flex items-center gap-3 px-4 py-3">
            <Skeleton className="size-9 shrink-0" />
            <div className="min-w-0 flex-1 space-y-2">
              <Skeleton className={cn('h-4', ancho)} />
              <Skeleton className="h-3 w-1/4" />
            </div>
            <Skeleton className="h-4 w-20 shrink-0" />
          </li>
        ))}
      </ul>
    </Card>
  )
}

function Tarjetas() {
  return (
    <div className="space-y-3">
      {ANCHOS.slice(0, 2).map((ancho) => (
        <Card key={ancho} className="space-y-4 p-5">
          <div className="flex items-start justify-between gap-3">
            <div className="flex-1 space-y-2">
              <Skeleton className={cn('h-5', ancho)} />
              <Skeleton className="h-3 w-16" />
            </div>
            <Skeleton className="h-6 w-28" />
          </div>
          <Skeleton className="h-3 w-3/5" />
        </Card>
      ))}
    </div>
  )
}

function Formulario() {
  return (
    <div className="space-y-4">
      <Skeleton className="h-11 w-full rounded-2xl" />
      <Skeleton className="h-11 w-full rounded-2xl" />
      <div className="flex flex-wrap gap-2">
        {ANCHOS.map((ancho) => (
          <Skeleton key={ancho} className="h-10 w-24" />
        ))}
      </div>
      <div className="grid grid-cols-2 gap-3">
        <Skeleton className="h-11 rounded-2xl" />
        <Skeleton className="h-11 rounded-2xl" />
      </div>
      <Skeleton className="h-11 w-full" />
    </div>
  )
}

function Inicio() {
  return (
    <div className="grid gap-x-10 gap-y-8 pt-2 lg:grid-cols-[minmax(0,6fr)_minmax(0,5fr)] lg:pt-6">
      <div className="space-y-8">
        <div className="space-y-3">
          <Skeleton className="h-4 w-40" />
          <Skeleton className="h-12 w-64 max-w-full lg:h-14" />
        </div>
        <Card className="space-y-4 rounded-4xl p-6">
          <Skeleton className="h-5 w-28" />
          <Skeleton className="h-8 w-48" />
        </Card>
      </div>
      <Filas cantidad={4} />
    </div>
  )
}

function Cuenta() {
  return (
    <Card className="space-y-3 p-5">
      <div className="flex items-start justify-between gap-3">
        <Skeleton className="h-6 w-2/5" />
        <Skeleton className="h-6 w-28" />
      </div>
      <Skeleton className="h-3 w-3/5" />
    </Card>
  )
}

function Reporte() {
  return (
    <div className="space-y-5">
      <Card className="space-y-4 p-5">
        <Skeleton className="h-3 w-1/3" />
        <Skeleton className="h-9 w-48" />
        <div className="grid grid-cols-2 gap-3">
          <Skeleton className="h-6 w-28" />
          <Skeleton className="h-6 w-28" />
        </div>
      </Card>
      <Filas cantidad={4} />
    </div>
  )
}

const FORMAS = {
  lista: () => <Filas cantidad={4} />,
  tarjetas: Tarjetas,
  formulario: Formulario,
  inicio: Inicio,
  cuenta: Cuenta,
  reporte: Reporte,
}

/**
 * Estado de carga con la forma de lo que va a llegar, en lugar de un «Cargando…» suelto.
 * Aparece tras un instante, para no parpadear cuando la API responde rápido.
 */
export function Cargando({
  forma,
  className,
}: {
  forma: keyof typeof FORMAS
  className?: string
}) {
  const Forma = FORMAS[forma]
  return (
    <div role="status" className={cn('animate-asomar', className)}>
      <span className="sr-only">Cargando…</span>
      <Forma />
    </div>
  )
}
