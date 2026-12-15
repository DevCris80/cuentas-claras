import { type ReactNode, useRef, useState } from 'react'

import { enfocarContenido } from '@/lib/foco'
import { AnclaDelTeclado, useEsPantallaAncha, useEsTactil } from '@/lib/pantalla'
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
 * ni deslizando el drawer. Abajo del panel queda el sitio de la digitadora de montos.
 */
export function PanelAdaptable(props: {
  abierto: boolean
  onCambiarAbierto: (abierto: boolean) => void
  titulo: string
  descripcion?: ReactNode
  ocupado?: boolean
  /** En pantallas táctiles ocupa toda la pantalla (registrar un movimiento). */
  pantallaCompletaEnTactil?: boolean
  children: ReactNode
}) {
  const tactil = useEsTactil()
  const [ancla, setAncla] = useState<HTMLElement | null>(null)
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

  const contenido = <AnclaDelTeclado value={ancla}>{props.children}</AnclaDelTeclado>

  if (tactil && props.pantallaCompletaEnTactil) {
    return (
      <Dialog open={props.abierto} onOpenChange={cambiarAbierto}>
        <DialogContent
          {...sinDescripcion}
          {...foco}
          className="top-0 left-0 flex h-dvh w-full max-w-none translate-x-0 translate-y-0 flex-col gap-2 rounded-none border-0 px-4 pt-[calc(env(safe-area-inset-top)+0.75rem)] pb-[calc(env(safe-area-inset-bottom)+0.75rem)]"
          claseDeCerrar="top-[calc(env(safe-area-inset-top)+0.625rem)] right-auto left-3 bg-tarjeta-elevada p-2"
        >
          <DialogHeader className="px-10 text-center">
            <DialogTitle>{props.titulo}</DialogTitle>
            {props.descripcion && <DialogDescription>{props.descripcion}</DialogDescription>}
          </DialogHeader>
          <div className="flex min-h-0 flex-1 flex-col overflow-y-auto">{contenido}</div>
        </DialogContent>
      </Dialog>
    )
  }

  if (ancha) {
    return (
      <Dialog open={props.abierto} onOpenChange={cambiarAbierto}>
        <DialogContent
          {...sinDescripcion}
          {...foco}
          className={tactil ? 'flex max-h-[90dvh] flex-col' : 'max-h-[90dvh] overflow-y-auto'}
        >
          <DialogHeader className="pr-8">
            <DialogTitle>{props.titulo}</DialogTitle>
            {props.descripcion && <DialogDescription>{props.descripcion}</DialogDescription>}
          </DialogHeader>
          {tactil ? (
            <>
              <div className="-mx-1 min-h-0 overflow-y-auto p-1">{contenido}</div>
              <div ref={setAncla} className="-mx-6 -mb-6 shrink-0 empty:hidden" />
            </>
          ) : (
            contenido
          )}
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
          {contenido}
        </div>
        <div ref={setAncla} className="shrink-0 empty:hidden" />
      </DrawerContent>
    </Drawer>
  )
}
