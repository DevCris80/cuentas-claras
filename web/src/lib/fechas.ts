/** Fechas sin hora, en el formato de la API (`"2026-01-31"`) y en la hora local del dispositivo. */

/** Tope de los campos de fecha: evita años de cinco cifras. */
export const FECHA_MAXIMA = '9999-12-31'

const formatoDeMes = new Intl.DateTimeFormat('es-CO', { month: 'long' })

/** La fecha de hoy según el reloj del dispositivo (no en UTC). */
export function hoy(): string {
  const ahora = new Date()
  const mes = String(ahora.getMonth() + 1).padStart(2, '0')
  const dia = String(ahora.getDate()).padStart(2, '0')
  return `${ahora.getFullYear()}-${mes}-${dia}`
}

/** `"2026-01-31"` → `"31/01/26"`. */
export function formatearFecha(fecha: string): string {
  const [anio, mes, dia] = fecha.split('-')
  return `${dia}/${mes}/${anio.slice(2)}`
}

/** `"2026-12-01"` → `"diciembre"`. */
export function nombreDelMes(fecha: string): string {
  const [anio, mes] = fecha.split('-').map(Number)
  return formatoDeMes.format(new Date(anio, mes - 1, 1))
}
