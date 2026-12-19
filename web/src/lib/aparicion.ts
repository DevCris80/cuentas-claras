/**
 * La aparición suave de las pantallas (`docs/diseno.md`, «Movimiento») solo se ve la
 * primera vez que se abre cada pantalla en la sesión: volver a ella no la repite.
 */

/** Las rutas con parámetros: todas sus direcciones son la misma pantalla. */
const CON_PARAMETRO = [
  { patron: /^\/cuentas\/(?!deudas$)[^/]+$/, pantalla: '/cuentas/:id' },
  { patron: /^\/planear\/metas\/[^/]+$/, pantalla: '/planear/metas/:metaId' },
  { patron: /^\/planear\/bolsillos\/[^/]+$/, pantalla: '/planear/bolsillos/:id' },
]

/** La pantalla a la que lleva una ruta: el detalle de cualquier cuenta es una sola. */
export function pantallaDe(ruta: string): string {
  const limpia = ruta.length > 1 ? ruta.replace(/\/+$/, '') : ruta
  return CON_PARAMETRO.find(({ patron }) => patron.test(limpia))?.pantalla ?? limpia
}

export interface RegistroDeVisitas {
  esPrimera: (pantalla: string) => boolean
  marcar: (pantalla: string) => void
}

/**
 * Qué pantallas ya se vieron. Preguntar y marcar van aparte: React puede pintar dos veces
 * antes de montar (modo estricto) y las dos deben animar.
 */
export function crearRegistroDeVisitas(): RegistroDeVisitas {
  const vistas = new Set<string>()
  return {
    esPrimera: (pantalla) => !vistas.has(pantalla),
    marcar: (pantalla) => {
      vistas.add(pantalla)
    },
  }
}
