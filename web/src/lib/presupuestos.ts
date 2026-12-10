import type { components } from '../api/schema'

export type Estado = components['schemas']['Estado']

type EstadoConUmbral = Estado | components['schemas']['EstadoDeCiclo']

const GRAVEDAD: Record<EstadoConUmbral, number> = { bien: 0, cerca: 1, excedido: 2, agotado: 2 }

/**
 * El umbral que se acaba de cruzar hacia arriba (80 % o 100 %), o `null` si no hay que avisar.
 * Sirve para el estado de un `Presupuesto` y para el de un `Ciclo` de `Bolsillo`.
 */
export function cruceDeUmbral<E extends EstadoConUmbral>(
  antes: E,
  despues: E,
): Exclude<E, 'bien'> | null {
  return despues !== 'bien' && GRAVEDAD[despues] > GRAVEDAD[antes]
    ? (despues as Exclude<E, 'bien'>)
    : null
}
