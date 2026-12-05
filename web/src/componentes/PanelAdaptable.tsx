import { type ReactNode, useRef, useState } from 'react'

import { enfocarContenido } from '@/lib/foco'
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
 * Con `ocupado` (mientras guarda o elimina) no se cierra: ni con Escape, ni tocando fuera,
 * ni deslizando el drawer.
 */
export function PanelAdaptable(props: {
  abierto: boolean
  onCambiarAbierto: (abierto: boolean) => void
  titulo: string
  descripcion?: ReactNode
  ocupado?: boolean
  children: ReactNode
}) {
  // Abierto, se queda con la forma con que se abrió: pasar de drawer a `Dialog` al girar
  // una tableta volvería a montar el contenido y perdería lo escrito.
  const anchaAhora = useEsPantallaAncha()
  const [anchaAlAbrir, setAnchaAlAbrir] = useState(anchaAhora)
  if (!props.abierto && anchaAlAbrir !== anchaAhora) setAnchaAlAbrir(anchaAhora)
  const ancha = props.abierto ? anchaAlAbrir : anchaAhora
  const cambiarAbierto = (abierto: boolean) => {
    if (!props.ocupado) props.onCambiarAbierto(abierto)
  }
  // Se abre sin `Trigger` (el «+», «Editar»...): Radix no sabe a quién devolver el foco al
  // cerrar. Se guarda quién lo tenía al abrir, antes de que el panel lo tome.
  const quienAbrio = useRef<HTMLElement | null>(null)
  const foco = {
    onOpenAutoFocus: () => {
      quienAbrio.current = elementoQueAbrio()
    },
    onCloseAutoFocus: (evento: Event) => {
      evento.preventDefault()
      const elemento = quienAbrio.current
      // Quien lo abrió pudo desaparecer (el estado vacío al crear la primera cuenta).
      if (elemento?.isConnected) elemento.focus()
      else enfocarContenido()
    },
  }
  // Sin descripción, Radix pide decir explícitamente que no la hay.
  const sinDescripcion = props.descripcion ? {} : { 'aria-describedby': undefined }

  if (ancha) {
    return (
      <Dialog open={props.abierto} onOpenChange={cambiarAbierto}>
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
    // `autoFocus`: sin él, Vaul deja el foco fuera del drawer al abrirlo. `dismissible`:
    // si Vaul no sabe que no puede cerrarse, deslizarlo lo deja a medio cerrar.
    <Drawer
      open={props.abierto}
      onOpenChange={cambiarAbierto}
      dismissible={!props.ocupado}
      autoFocus
    >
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
