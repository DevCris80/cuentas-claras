import * as ToggleGroupPrimitive from '@radix-ui/react-toggle-group'
import type * as React from 'react'

import { cn } from '@/lib/utilidades'

function ToggleGroup({
  className,
  ...props
}: React.ComponentProps<typeof ToggleGroupPrimitive.Root>) {
  return (
    <ToggleGroupPrimitive.Root
      data-slot="toggle-group"
      className={cn(
        'flex w-fit items-center gap-1 rounded-2xl bg-tarjeta-elevada/50 p-1 text-secundario',
        className,
      )}
      {...props}
    />
  )
}

function ToggleGroupItem({
  className,
  ...props
}: React.ComponentProps<typeof ToggleGroupPrimitive.Item>) {
  return (
    <ToggleGroupPrimitive.Item
      data-slot="toggle-group-item"
      className={cn(
        'inline-flex min-w-0 items-center justify-center gap-1.5 rounded-full px-4 py-2 text-sm font-medium',
        'outline-none transition-colors focus-visible:ring-2 focus-visible:ring-acento/40',
        'hover:text-texto disabled:pointer-events-none disabled:opacity-50',
        'data-[state=on]:bg-seleccion-fondo data-[state=on]:text-seleccion-texto data-[state=on]:shadow-suave',
        'data-[state=on]:hover:text-seleccion-texto',
        className,
      )}
      {...props}
    />
  )
}

export { ToggleGroup, ToggleGroupItem }
