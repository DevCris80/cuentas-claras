import { createContext, useSyncExternalStore } from 'react'

/** Desde aquí la navegación pasa a la barra lateral. Es el corte `lg` de Tailwind. */
const PANTALLA_ANCHA = '(min-width: 64rem)'

function suscribir(avisar: () => void) {
  const consulta = window.matchMedia(PANTALLA_ANCHA)
  consulta.addEventListener('change', avisar)
  return () => consulta.removeEventListener('change', avisar)
}

/** El puntero principal es el dedo. Un portátil táctil con mouse no cuenta. */
const PANTALLA_TACTIL = '(pointer: coarse)'

function suscribirAlPuntero(avisar: () => void) {
  const consulta = window.matchMedia(PANTALLA_TACTIL)
  consulta.addEventListener('change', avisar)
  return () => consulta.removeEventListener('change', avisar)
}

/** Si se usa con el dedo: entonces los montos se escriben con la digitadora de la app. */
export function useEsTactil(): boolean {
  return useSyncExternalStore(suscribirAlPuntero, () => window.matchMedia(PANTALLA_TACTIL).matches)
}

/**
 * Dónde pone su digitadora un campo de monto: abajo del panel que lo contiene (`null` mientras
 * el panel se monta). Sin panel (`undefined`), fija abajo de la pantalla.
 */
export const AnclaDelTeclado = createContext<HTMLElement | null | undefined>(undefined)

/** Si la pantalla es ancha (PC). Se actualiza al girar el celular o cambiar el tamaño. */
export function useEsPantallaAncha(): boolean {
  return useSyncExternalStore(suscribir, () => window.matchMedia(PANTALLA_ANCHA).matches)
}
