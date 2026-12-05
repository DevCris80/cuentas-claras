import type * as React from 'react'

import { cn } from '@/lib/utilidades'

function Input({ className, type, ...props }: React.ComponentProps<'input'>) {
  return (
    <input
      type={type}
      data-slot="input"
      className={cn(
        'flex h-11 w-full min-w-0 rounded-2xl border border-borde bg-tarjeta px-4 py-2',
        'text-base text-texto shadow-suave outline-none transition-colors',
        'placeholder:text-secundario',
        'focus-visible:border-acento focus-visible:ring-2 focus-visible:ring-acento/20',
        'disabled:cursor-not-allowed disabled:opacity-50',
        'aria-invalid:border-gasto aria-invalid:ring-2 aria-invalid:ring-gasto/20',
        className,
      )}
      {...props}
    />
  )
}

export { Input }
