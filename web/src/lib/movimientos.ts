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
  /** `null` es «ninguno»; sin definir, no se manda (al registrar, el formulario preselecciona). */
  bolsillo_id?: string | null
  /** Solo al registrar un ingreso: el `Bolsillo` que se recarga con él. */
  recarga_bolsillo_id?: string
  /** El gasto es la cuota de manejo de ese corte de la tarjeta: la API la da por atendida. */
  cuota_de_manejo_del_corte?: string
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
      consultas.invalidateQueries({ queryKey: CLAVES.bolsillos }),
    ])
}

/**
 * Guarda un Movimiento y, si es un gasto que hizo cruzar el 80 % o el 100 % del Presupuesto
 * de su Categoría en ese mes o del Ciclo actual de su Bolsillo, avisa. Si no se puede
 * consultar, guarda sin avisar.
 */
export async function guardarConAviso<T>(
  valores: ValoresDeMovimiento,
  categorias: components['schemas']['CategoriaLeida'][],
  guardar: () => Promise<T>,
): Promise<T> {
  if (valores.tipo !== 'gasto') return guardar()
  const mes = valores.fecha
  const presupuestos = (signal?: AbortSignal) =>
    pedir(api.GET('/presupuestos/alertas', { params: { query: { mes } }, signal })).catch(
      () => null,
    )
  const bolsillos = async (signal?: AbortSignal) =>
    valores.bolsillo_id
      ? pedir(api.GET('/bolsillos/alertas', { signal })).catch(() => null)
      : null
  const deLaCategoria = (p: { categoria_id: string }) => p.categoria_id === valores.categoria_id
  const elDelGasto = (b: { id: string }) => b.id === valores.bolsillo_id

  // Con tiempo límite: estas consultas van antes de guardar y no pueden retener el gasto.
  const limite = AbortSignal.timeout(2000)
  const [antes, bolsillosAntes] = await Promise.all([presupuestos(limite), bolsillos(limite)])
  const guardado = await guardar()
  avisarSiCruza<components['schemas']['PresupuestoLeido']>(antes, presupuestos, deLaCategoria, (p) => p.estado, (ahora, pasado) => {
    const categoria = categorias.find((c) => c.id === valores.categoria_id)?.nombre ?? ''
    const que = pasado ? 'Superaste el' : 'Estás cerca del'
    toast.warning(`${que} presupuesto de ${categoria} en ${nombreDelMes(mes)}.`, {
      description: `Llevas ${formatearCOP(ahora.gastado)} de ${formatearCOP(ahora.limite)} (${ahora.porcentaje} %).`,
    })
  })
  avisarSiCruza<components['schemas']['BolsilloLeido']>(bolsillosAntes, bolsillos, elDelGasto, (b) => b.ciclo.estado, (ahora, pasado) => {
    const { consumido, cupo, porcentaje } = ahora.ciclo
    const que = pasado ? 'Se agotó' : 'Está por agotarse'
    toast.warning(`${que} el bolsillo ${ahora.nombre}.`, {
      description: `Llevas ${formatearCOP(consumido)} de ${formatearCOP(cupo)} (${porcentaje} %).`,
    })
  })
  return guardado
}

/**
 * Vuelve a consultar las alertas y avisa si lo buscado cruzó un umbral (`pasado`: el del
 * 100 %). No se espera: el aviso no retrasa el registro.
 */
function avisarSiCruza<T>(
  antes: T[] | null,
  consultar: () => Promise<T[] | null>,
  esEste: (alerta: T) => boolean,
  estadoDe: (alerta: T) => Parameters<typeof cruceDeUmbral>[0],
  avisar: (ahora: T, pasado: boolean) => void,
) {
  if (!antes) return
  void consultar().then((despues) => {
    const ahora = despues?.find(esEste)
    if (!ahora) return
    const previo = antes.find(esEste)
    const cruce = cruceDeUmbral(previo ? estadoDe(previo) : 'bien', estadoDe(ahora))
    if (cruce) avisar(ahora, cruce !== 'cerca')
  })
}
