/**
 * Períodos de los reportes: un par de fechas sin hora, ambas incluidas, en el formato de la
 * API (`"2026-01-31"`) y según el reloj del dispositivo (no en UTC).
 */

export interface Periodo {
  desde: string
  hasta: string
}

function aTexto(fecha: Date): string {
  const mes = String(fecha.getMonth() + 1).padStart(2, '0')
  const dia = String(fecha.getDate()).padStart(2, '0')
  return `${fecha.getFullYear()}-${mes}-${dia}`
}

/** Del primer al último día del mes que está `meses` meses después (o antes) del de `ahora`. */
function mes(ahora: Date, meses: number): Periodo {
  const anio = ahora.getFullYear()
  const numero = ahora.getMonth() + meses
  return {
    desde: aTexto(new Date(anio, numero, 1)),
    // El día 0 del mes siguiente es el último de este: 28, 29, 30 o 31.
    hasta: aTexto(new Date(anio, numero + 1, 0)),
  }
}

/** Del día 1 al último día del mes en curso. */
export function esteMes(ahora = new Date()): Periodo {
  return mes(ahora, 0)
}

/** El mes anterior completo; en enero, diciembre del año pasado. */
export function mesPasado(ahora = new Date()): Periodo {
  return mes(ahora, -1)
}

/** Del 1 de enero al 31 de diciembre del año en curso. */
export function esteAnio(ahora = new Date()): Periodo {
  const anio = ahora.getFullYear()
  return { desde: aTexto(new Date(anio, 0, 1)), hasta: aTexto(new Date(anio, 11, 31)) }
}

export function esElMismoPeriodo(a: Periodo, b: Periodo): boolean {
  return a.desde === b.desde && a.hasta === b.hasta
}

/** Los períodos que se eligen con un toque. */
export const ATAJOS: { nombre: string; periodo: () => Periodo }[] = [
  { nombre: 'Este mes', periodo: esteMes },
  { nombre: 'Mes pasado', periodo: mesPasado },
  { nombre: 'Este año', periodo: esteAnio },
]
