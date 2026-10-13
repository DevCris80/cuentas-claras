/**
 * Montos en COP. La API los manda y los recibe como texto decimal (`"1500000.00"`),
 * para no perder centavos por el camino.
 */

/** El monto más grande que guarda la API: 14 dígitos, 2 de ellos decimales. */
export const MONTO_MAXIMO = 999_999_999_999.99

const formatoCOP = new Intl.NumberFormat('es-CO', {
  style: 'currency',
  currency: 'COP',
  minimumFractionDigits: 0,
  maximumFractionDigits: 2,
})
// Con centavos se muestran siempre los dos: "$ 80.000,50", no "$ 80.000,5".
const formatoCOPConCentavos = new Intl.NumberFormat('es-CO', {
  style: 'currency',
  currency: 'COP',
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
})

/** `"1500000.00"` → `"$ 1.500.000"`; `"80000.50"` → `"$ 80.000,50"`. */
export function formatearCOP(monto: string | number): string {
  const valor = Number(monto)
  return (Number.isInteger(valor) ? formatoCOP : formatoCOPConCentavos).format(valor)
}

/** El monto de la API listo para un `<input type="number">`: sin los centavos si son cero. */
export function montoParaCampo(monto: string): string {
  return monto.replace(/\.00$/, '')
}

export function esNegativo(monto: string): boolean {
  return Number(monto) < 0
}
