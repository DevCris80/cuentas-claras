import type { ReactNode } from 'react'

import { PanelAdaptable } from './PanelAdaptable'
import { Button } from './ui/button'

/**
 * Pide confirmar antes de eliminar algo que no se puede recuperar. El resultado lo avisa
 * un toast de quien elimina; este panel solo pregunta.
 */
export function ConfirmarEliminacion(props: {
  abierto: boolean
  onCambiarAbierto: (abierto: boolean) => void
  titulo: string
  children: ReactNode
  eliminando: boolean
  onConfirmar: () => void
}) {
  return (
    <PanelAdaptable
      abierto={props.abierto}
      onCambiarAbierto={(abierto) => !props.eliminando && props.onCambiarAbierto(abierto)}
      titulo={props.titulo}
      descripcion={props.children}
    >
      <div className="grid grid-cols-2 gap-2 pt-2">
        <Button
          variant="secondary"
          type="button"
          disabled={props.eliminando}
          onClick={() => props.onCambiarAbierto(false)}
        >
          Cancelar
        </Button>
        <Button
          variant="destructive"
          type="button"
          disabled={props.eliminando}
          onClick={props.onConfirmar}
        >
          {props.eliminando ? 'Eliminando…' : 'Sí, eliminar'}
        </Button>
      </div>
    </PanelAdaptable>
  )
}
