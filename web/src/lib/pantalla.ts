import { useSyncExternalStore } from 'react'

/** Desde aquí la navegación pasa a la barra lateral. Es el corte `lg` de Tailwind. */
const PANTALLA_ANCHA = '(min-width: 64rem)'

function suscribir(avisar: () => void) {
  const consulta = window.matchMedia(PANTALLA_ANCHA)
  consulta.addEventListener('change', avisar)
  return () => consulta.removeEventListener('change', avisar)
}

/** Si la pantalla es ancha (PC). Se actualiza al girar el celular o cambiar el tamaño. */
export function useEsPantallaAncha(): boolean {
  return useSyncExternalStore(suscribir, () => window.matchMedia(PANTALLA_ANCHA).matches)
}
