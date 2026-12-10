import { useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'

import type { components } from '../api/schema'
import { api, pedir } from './api'
import { CLAVES } from './consultas'
import { formatearCOP } from './dinero'
import { nombreDelMes } from './fechas'
import { cruceDeUmbral } from './presupuestos'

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

/**
 * Guarda un Movimiento y, si es un gasto que hizo cruzar el 80 % o el 100 % del Presupuesto
 * de su Categoría en ese mes, avisa. Si no se puede consultar, guarda sin avisar.
 */
export async function guardarConAviso<T>(
  valores: ValoresDeMovimiento,
  categorias: components['schemas']['CategoriaLeida'][],
  guardar: () => Promise<T>,
): Promise<T> {
  if (valores.tipo !== 'gasto') return guardar()
  const mes = valores.fecha
  // Con tiempo límite: la consulta previa va antes de guardar y no puede retener el gasto.
  const alertas = () =>
    pedir(
      api.GET('/presupuestos/alertas', {
        params: { query: { mes } },
        signal: AbortSignal.timeout(2000),
      }),
    ).catch(() => null)
  const deLaCategoria = (p: { categoria_id: string }) => p.categoria_id === valores.categoria_id

  const antes = await alertas()
  const guardado = await guardar()
  // Sin `await`: el aviso no retrasa el registro.
  if (antes) {
    void alertas().then((despues) => {
      const ahora = despues?.find(deLaCategoria)
      if (!ahora) return
      const cruce = cruceDeUmbral(antes.find(deLaCategoria)?.estado ?? 'bien', ahora.estado)
      if (!cruce) return
      const categoria = categorias.find((c) => c.id === valores.categoria_id)?.nombre ?? ''
      const que = cruce === 'excedido' ? 'Superaste el' : 'Estás cerca del'
      toast.warning(`${que} presupuesto de ${categoria} en ${nombreDelMes(mes)}.`, {
        description: `Llevas ${formatearCOP(ahora.gastado)} de ${formatearCOP(ahora.limite)} (${ahora.porcentaje} %).`,
      })
    })
  }
  return guardado
}
