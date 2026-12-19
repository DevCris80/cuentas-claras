import { useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'

import type { components } from '../api/schema'
import { api, pedir } from './api'
import { CLAVES } from './consultas'
import { formatearCOP } from './dinero'
import { cruceDeUmbral } from './bolsillos'

export type Tipo = components['schemas']['TipoDeCategoria']

/** Dónde se recuerda la última `Cuenta` de dinero usada, para no tener que elegirla en cada registro. */
const ULTIMA_CUENTA = 'cuentas-claras:ultima-cuenta'

export function leerUltimaCuenta(): string {
  try {
    return localStorage.getItem(ULTIMA_CUENTA) ?? ''
  } catch {
    return '' // Sin almacenamiento (modo privado): se usa la primera cuenta.
  }
}

export function recordarCuenta(cuentaId: string) {
  try {
    localStorage.setItem(ULTIMA_CUENTA, cuentaId)
  } catch {
    // Sin almacenamiento no se recuerda; registrar sigue funcionando.
  }
}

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
      consultas.invalidateQueries({ queryKey: CLAVES.bolsillos }),
    ])
}

/**
 * Guarda un Movimiento y, si es un gasto que hizo cruzar el 80 % o el 100 % del Ciclo actual
 * de su Bolsillo, avisa. Si no se puede consultar, guarda sin avisar.
 */
export async function guardarConAviso<T>(
  valores: ValoresDeMovimiento,
  guardar: () => Promise<T>,
): Promise<T> {
  const bolsilloId = valores.bolsillo_id
  if (valores.tipo !== 'gasto' || !bolsilloId) return guardar()
  const estado = (signal?: AbortSignal) =>
    pedir(api.GET('/bolsillos/alertas', { signal }))
      .then((alertas) => alertas.find((b) => b.id === bolsilloId))
      .catch(() => null)

  // Con tiempo límite: esta consulta va antes de guardar y no puede retener el gasto.
  const antes = await estado(AbortSignal.timeout(2000))
  const guardado = await guardar()
  // `null` es que no se pudo consultar; sin definir, que no estaba en alerta.
  if (antes !== null) {
    // No se espera: el aviso no retrasa el registro.
    void estado().then((ahora) => {
      if (!ahora) return
      const cruce = cruceDeUmbral(antes?.ciclo.estado ?? 'bien', ahora.ciclo.estado)
      if (!cruce) return
      const { consumido, cupo, porcentaje } = ahora.ciclo
      toast.warning(`${cruce === 'agotado' ? 'Se agotó' : 'Está por agotarse'} el bolsillo ${ahora.nombre}.`, {
        description: `Llevas ${formatearCOP(consumido)} de ${formatearCOP(cupo)} (${porcentaje} %).`,
      })
    })
  }
  return guardado
}
