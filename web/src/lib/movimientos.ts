import { useQueryClient } from '@tanstack/react-query'

import type { components } from '../api/schema'
import { CLAVES } from './consultas'

export type Tipo = components['schemas']['TipoDeCategoria']

export const TIPOS_DE_MOVIMIENTO: { tipo: Tipo; nombre: string }[] = [
  { tipo: 'gasto', nombre: 'Gasto' },
  { tipo: 'ingreso', nombre: 'Ingreso' },
]

export interface ValoresDeMovimiento {
  tipo: Tipo
  monto: string
  cuenta_id: string
  categoria_id: string
  fecha: string
  descripcion: string
}

/** Tras cambiar un Movimiento también cambian los saldos de las Cuentas y los reportes. */
export function useRefrescarMovimientos() {
  const consultas = useQueryClient()
  return () =>
    Promise.all([
      consultas.invalidateQueries({ queryKey: CLAVES.movimientos }),
      consultas.invalidateQueries({ queryKey: CLAVES.cuentas }),
      // El inicio muestra el reporte del mes: se actualiza al registrar desde el «+».
      consultas.invalidateQueries({ queryKey: CLAVES.reportes }),
      consultas.invalidateQueries({ queryKey: CLAVES.presupuestos }),
    ])
}
