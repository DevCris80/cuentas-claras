import type { components } from '../api/schema'

type Bolsillo = components['schemas']['BolsilloLeido']

/**
 * El `Bolsillo` que viene elegido en «Descontar de»: el de la `Categoría` del gasto que tiene
 * su `Cuenta` como sugerida (el primero por nombre si son varios), o `null` si ninguno.
 */
export function bolsilloPreseleccionado(
  categoriaId: string,
  cuentaId: string,
  bolsillos: Pick<Bolsillo, 'id' | 'nombre' | 'categoria_id' | 'cuenta_ids'>[],
): string | null {
  const coinciden = bolsillos
    .filter((b) => b.categoria_id === categoriaId && b.cuenta_ids.includes(cuentaId))
    .sort((a, b) => a.nombre.localeCompare(b.nombre, 'es'))
  return coinciden[0]?.id ?? null
}

type EstadoDeCiclo = components['schemas']['EstadoDeCiclo']

const GRAVEDAD: Record<EstadoDeCiclo, number> = { bien: 0, cerca: 1, agotado: 2 }

/** El umbral que el `Ciclo` acaba de cruzar hacia arriba (80 % o 100 %), o `null` si no hay que avisar. */
export function cruceDeUmbral(
  antes: EstadoDeCiclo,
  despues: EstadoDeCiclo,
): Exclude<EstadoDeCiclo, 'bien'> | null {
  return despues !== 'bien' && GRAVEDAD[despues] > GRAVEDAD[antes] ? despues : null
}
