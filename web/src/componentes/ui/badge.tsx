import { cva, type VariantProps } from 'class-variance-authority'
import type * as React from 'react'

import { cn } from '@/lib/utilidades'

const variantesDeBadge = cva(
  'inline-flex items-center justify-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-semibold whitespace-nowrap',
  {
    variants: {
      variant: {
        default: 'bg-hover text-texto',
        acento: 'bg-acento text-sobre-acento',
        contorno: 'border border-borde text-secundario',
      },
    },
    defaultVariants: { variant: 'default' },
  },
)

function Badge({
  className,
  variant,
  ...props
}: React.ComponentProps<'span'> & VariantProps<typeof variantesDeBadge>) {
  return (
    <span data-slot="badge" className={cn(variantesDeBadge({ variant }), className)} {...props} />
  )
}

export { Badge }
