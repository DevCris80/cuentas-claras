import { Slot } from '@radix-ui/react-slot'
import { cva, type VariantProps } from 'class-variance-authority'
import type * as React from 'react'

import { cn } from '@/lib/utilidades'

const variantesDeBoton = cva(
  [
    'inline-flex shrink-0 items-center justify-center gap-2 rounded-full font-medium whitespace-nowrap',
    'transition-colors outline-none focus-visible:ring-2 focus-visible:ring-acento/50',
    'focus-visible:ring-offset-2 focus-visible:ring-offset-fondo',
    'disabled:pointer-events-none disabled:opacity-50',
    '[&_svg]:pointer-events-none [&_svg]:shrink-0',
  ],
  {
    variants: {
      variant: {
        default: 'bg-acento text-sobre-acento shadow-suave hover:bg-acento-hover',
        secondary:
          'bg-tarjeta-elevada text-texto shadow-suave hover:bg-tarjeta-elevada/80',
        outline:
          'border border-borde bg-tarjeta text-texto shadow-suave hover:bg-tarjeta-elevada/50',
        ghost: 'text-acento-texto hover:bg-hover hover:text-texto',
        'ghost-destructive': 'text-gasto hover:bg-gasto/10',
        destructive: 'bg-peligro text-sobre-acento shadow-suave hover:bg-peligro-hover',
        link: 'text-acento-texto underline-offset-4 hover:underline',
      },
      size: {
        default: 'h-11 px-5 text-base',
        sm: 'h-9 px-4 text-sm [&_svg]:size-4',
        lg: 'h-12 px-6 text-base',
        icon: 'size-10 [&_svg]:size-5',
      },
    },
    defaultVariants: { variant: 'default', size: 'default' },
  },
)

function Button({
  className,
  variant,
  size,
  asChild = false,
  ...props
}: React.ComponentProps<'button'> &
  VariantProps<typeof variantesDeBoton> & { asChild?: boolean }) {
  const Componente = asChild ? Slot : 'button'
  return (
    <Componente
      data-slot="button"
      className={cn(variantesDeBoton({ variant, size, className }))}
      {...props}
    />
  )
}

export { Button }
