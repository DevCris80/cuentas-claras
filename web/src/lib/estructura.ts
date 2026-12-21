import { useOutletContext } from 'react-router'

import type { AccionDeDeuda } from './deudas'

/** Con qué se abre el registro de una Deuda: una deuda y/o una acción ya elegidas. */
export interface OpcionesDeDeuda {
  deudaId?: string
  accion?: AccionDeDeuda
}

/** Lo que el marco de las pantallas privadas (`Estructura`) les da a sus pantallas. */
export interface ContextoDeEstructura {
  /** Abre el registro rápido de un Movimiento (drawer o `Dialog`). */
  abrirMovimiento: () => void
  /** Abre el registro de un abono o gasto en una Deuda, con lo que se sepa de antemano. */
  abrirDeuda: (opciones?: OpcionesDeDeuda) => void
}

/** Para que una pantalla abra los registros rápidos sin tener su propio formulario. */
export function useRegistro(): ContextoDeEstructura {
  return useOutletContext<ContextoDeEstructura>()
}
