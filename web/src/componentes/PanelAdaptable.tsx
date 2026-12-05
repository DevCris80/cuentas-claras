import { type ReactNode, useRef } from 'react'

import { useEsPantallaAncha } from '@/lib/pantalla'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from './ui/dialog'
import {
  Drawer,
  DrawerContent,
  DrawerDescription,
  DrawerHeader,
  DrawerTitle,
} from './ui/drawer'

/**
 * Quién tiene el foco al abrir el panel. Si es la opción de un menú (que desaparece al
 * elegirla), el botón que abrió ese menú: Radix lo enlaza con `aria-labelledby`.
 */
function elementoQueAbrio(): HTMLElement | null {
  const activo = document.activeElement
  if (!(activo instanceof HTMLElement)) return null
  const menu = activo.closest('[role="menu"]')
  const disparador = menu && document.getElementById(menu.getAttribute('aria-labelledby') ?? '')
  return disparador ?? activo
}

/**
 * Un flujo que se abre encima de la pantalla (registrar, editar, filtrar, confirmar): un
 * drawer táctil de Vaul en el celular y un `Dialog` en PC, con el mismo contenido.
 */
export function PanelAdaptable(props: {
  abierto: boolean
  onCambiarAbierto: (abierto: boolean) => void
  titulo: string
  descripcion?: ReactNode
  children: ReactNode
}) {
  const ancha = useEsPantallaAncha()
  // Se abre sin `Trigger` (el «+», «Editar»...): Radix no sabe a quién devolver el foco al
  // cerrar. Se guarda quién lo tenía al abrir, antes de que el panel lo tome.
  const quienAbrio = useRef<HTMLElement | null>(null)
  const foco = {
    onOpenAutoFocus: () => {
      quienAbrio.current = elementoQueAbrio()
    },
    onCloseAutoFocus: (evento: Event) => {
      const elemento = quienAbrio.current
      if (elemento?.isConnected) {
        evento.preventDefault()
        elemento.focus()
      }
    },
  }
  // Sin descripción, Radix pide decir explícitamente que no la hay.
  const sinDescripcion = props.descripcion ? {} : { 'aria-describedby': undefined }

  if (ancha) {
    return (
      <Dialog open={props.abierto} onOpenChange={props.onCambiarAbierto}>
        <DialogContent {...sinDescripcion} {...foco} className="max-h-[90dvh] overflow-y-auto">
          <DialogHeader className="pr-8">
            <DialogTitle>{props.titulo}</DialogTitle>
            {props.descripcion && <DialogDescription>{props.descripcion}</DialogDescription>}
          </DialogHeader>
          {props.children}
        </DialogContent>
      </Dialog>
    )
  }

  return (
    // `autoFocus`: sin él, Vaul deja el foco fuera del drawer al abrirlo.
    <Drawer open={props.abierto} onOpenChange={props.onCambiarAbierto} autoFocus>
      <DrawerContent {...sinDescripcion} {...foco}>
        <DrawerHeader>
          <DrawerTitle>{props.titulo}</DrawerTitle>
          {props.descripcion && <DrawerDescription>{props.descripcion}</DrawerDescription>}
        </DrawerHeader>
        <div className="overflow-y-auto px-6 pb-[calc(env(safe-area-inset-bottom)+1.5rem)]">
          {props.children}
        </div>
      </DrawerContent>
    </Drawer>
  )
}
