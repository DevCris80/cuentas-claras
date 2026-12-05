import NumberFlow from '@number-flow/react'

import { cn } from '@/lib/utilidades'

/**
 * Un monto en COP que anima sus cambios. NumberFlow respeta `prefers-reduced-motion`
 * por sí solo (`respectMotionPreference` viene activo).
 */
export function MontoAnimado({
  valor,
  className,
}: {
  valor: string | number
  className?: string
}) {
  const numero = Number(valor)
  // Igual que `formatearCOP`: con centavos se muestran siempre los dos.
  const decimales = Number.isInteger(numero) ? 0 : 2

  return (
    <NumberFlow
      value={numero}
      locales="es-CO"
      format={{
        style: 'currency',
        currency: 'COP',
        minimumFractionDigits: decimales,
        maximumFractionDigits: decimales,
      }}
      className={cn('tabular-nums', className)}
    />
  )
}
