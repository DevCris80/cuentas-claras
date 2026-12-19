import { CreditCard, ReceiptText } from 'lucide-react'
import type { ReactNode } from 'react'

import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from './ui/dropdown-menu'

/**
 * El mini-menú de los botones de registrar: elegir entre un Movimiento y un registro en una
 * Deuda. `children` es el botón que lo abre.
 */
export function MenuDeRegistro(props: {
  onMovimiento: () => void
  onDeuda: () => void
  side?: 'top' | 'bottom' | 'left' | 'right'
  align?: 'start' | 'center' | 'end'
  sideOffset?: number
  children: ReactNode
}) {
  return (
    // Sin modal: Radix bloquearía el foco y el puntero justo cuando se abre el panel.
    <DropdownMenu modal={false}>
      <DropdownMenuTrigger asChild>{props.children}</DropdownMenuTrigger>
      <DropdownMenuContent side={props.side} align={props.align} sideOffset={props.sideOffset}>
        <DropdownMenuItem onSelect={props.onMovimiento}>
          <ReceiptText className="size-4 text-secundario" aria-hidden="true" />
          Movimiento
        </DropdownMenuItem>
        <DropdownMenuItem onSelect={props.onDeuda}>
          <CreditCard className="size-4 text-secundario" aria-hidden="true" />
          Deuda
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  )
}
