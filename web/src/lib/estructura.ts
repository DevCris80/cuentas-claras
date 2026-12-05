import { useOutletContext } from 'react-router'

/** Lo que el marco de las pantallas privadas (`Estructura`) les da a sus pantallas. */
export interface ContextoDeEstructura {
  /** Abre el registro rápido de un Movimiento (drawer o `Dialog`). */
  abrirRegistro: () => void
}

/** Para que una pantalla abra el registro rápido sin tener su propio formulario. */
export function useAbrirRegistro(): () => void {
  return useOutletContext<ContextoDeEstructura>().abrirRegistro
}
