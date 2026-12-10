import { useQuery } from '@tanstack/react-query'

import { api, pedir } from './api'

/**
 * Claves de TanStack Query que comparten varias pantallas: invalidar una refresca a todas.
 * Por prefijo: `['movimientos']` también refresca la lista filtrada y la del inicio.
 */
export const CLAVES = {
  cuentas: ['cuentas'],
  categorias: ['categorias'],
  movimientos: ['movimientos'],
  transferencias: ['transferencias'],
  reportes: ['reportes'],
  presupuestos: ['presupuestos'],
  metas: ['metas'],
  bolsillos: ['bolsillos'],
} as const

/** Las `Cuenta`s del usuario, con su saldo. */
export function useCuentas() {
  return useQuery({ queryKey: CLAVES.cuentas, queryFn: () => pedir(api.GET('/cuentas')) })
}

/** Los `Bolsillo`s del usuario, con su `Ciclo` actual. */
export function useBolsillos() {
  return useQuery({ queryKey: CLAVES.bolsillos, queryFn: () => pedir(api.GET('/bolsillos')) })
}

/** Las `Categoría`s del usuario, de los dos tipos. */
export function useCategorias() {
  return useQuery({
    queryKey: CLAVES.categorias,
    queryFn: () => pedir(api.GET('/categorias')),
  })
}
