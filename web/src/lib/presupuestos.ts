import type { components } from '../api/schema'

export type Estado = components['schemas']['Estado']

const GRAVEDAD: Record<Estado, number> = { bien: 0, cerca: 1, excedido: 2 }

/** El umbral que se acaba de cruzar hacia arriba (80 % o 100 %), o `null` si no hay que avisar. */
export function cruceDeUmbral(antes: Estado, despues: Estado): 'cerca' | 'excedido' | null {
  return despues !== 'bien' && GRAVEDAD[despues] > GRAVEDAD[antes] ? despues : null
}
