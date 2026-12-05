import type * as React from 'react'

import { cn } from '@/lib/utilidades'

function Skeleton({ className, ...props }: React.ComponentProps<'div'>) {
  return (
    <div
      data-slot="skeleton"
      aria-hidden="true"
      className={cn('animate-pulse rounded-full bg-tarjeta-elevada', className)}
      {...props}
    />
  )
}

export { Skeleton }
