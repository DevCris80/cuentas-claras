/**
 * Montos en COP. La API los manda y los recibe como texto decimal (`"1500000.00"`),
 * para no perder centavos por el camino. En pantalla y al escribir se usa el formato
 * colombiano: punto para miles, coma para decimales. Reglas en `docs/diseno.md`.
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

export function esNegativo(monto: string): boolean {
  return Number(monto) < 0
}

/** Un monto de la API en centavos, sin pasar por punto flotante: `"-0.50"` → `-50n`. */
export function aCentavos(monto: string): bigint {
  const negativo = monto.startsWith('-')
  const [entero = '', decimales = ''] = monto.replace('-', '').split('.')
  const centavos = BigInt(entero || '0') * 100n + BigInt((decimales + '00').slice(0, 2))
  return negativo ? -centavos : centavos
}

/** El texto decimal de la API para esos centavos: `-50n` → `"-0.50"`. */
export function deCentavos(centavos: bigint): string {
  const signo = centavos < 0n ? '-' : ''
  const absoluto = centavos < 0n ? -centavos : centavos
  return `${signo}${absoluto / 100n}.${(absoluto % 100n).toString().padStart(2, '0')}`
}

/** Suma exacta de montos de la API: ["1500000.00", "80000.50"] → "1580000.50". */
export function sumarMontos(montos: string[]): string {
  return deCentavos(montos.reduce((suma, monto) => suma + aCentavos(monto), 0n))
}

/** Pone un punto cada tres dígitos: `"1500000"` → `"1.500.000"`. */
function agruparMiles(entero: string): string {
  return entero.replace(/\B(?=(\d{3})+(?!\d))/g, '.')
}

/** Los dígitos de `texto`, sin nada más. */
function soloDigitos(texto: string): string {
  return texto.replace(/\D/g, '')
}

/**
 * ¿El texto está en formato inglés (`"1,500,000"`, `"1,500,000.50"`)? Hace falta más de
 * una coma y que los grupos de miles tengan tres dígitos. Así una segunda coma tecleada
 * en `"80000,5"` no cambia el monto. El signo, el `$` y los espacios no cuentan.
 */
function pareceIngles(texto: string): boolean {
  const [antesDelPunto] = texto.replace(/[^\d.,]/g, '').split('.')
  const grupos = (antesDelPunto ?? '').split(',')
  if (grupos.length < 3) {
    return false
  }
  const [primero, ...resto] = grupos
  return /^\d{1,3}$/.test(primero ?? '') && resto.every((grupo) => /^\d{3}$/.test(grupo))
}

interface MontoPartido {
  negativo: boolean
  entero: string
  decimales: string
  /** El texto trae una coma decimal, aunque todavía no tenga cifras detrás. */
  comaDecimal: boolean
}

/** Separa lo escrito en signo, dígitos enteros y hasta dos decimales, sin agrupar. */
function partirMonto(texto: string): MontoPartido {
  const negativo = texto.includes('-')
  const ingles = pareceIngles(texto)
  let entero: string
  let decimales: string

  if (ingles) {
    // Formato inglés: las comas son de miles y el punto, decimal.
    const sinComas = texto.replace(/,/g, '')
    const punto = sinComas.lastIndexOf('.')
    entero = soloDigitos(punto === -1 ? sinComas : sinComas.slice(0, punto))
    decimales = punto === -1 ? '' : soloDigitos(sinComas.slice(punto + 1))
  } else {
    // Formato colombiano: el punto es de miles y la coma, decimal. Una coma de más se
    // descarta junto con su punto: "80000,5,5" → "80.000,55".
    const coma = texto.indexOf(',')
    entero = soloDigitos(coma === -1 ? texto : texto.slice(0, coma))
    decimales = coma === -1 ? '' : soloDigitos(texto.slice(coma + 1))
  }

  decimales = decimales.slice(0, 2)
  // Sin ceros a la izquierda, pero un cero suelto se queda: "007" → "7", "00" → "0".
  entero = entero.replace(/^0+(?=\d)/, '')

  return { negativo, entero, decimales, comaDecimal: !ingles && texto.includes(',') }
}

/** Arma el texto visible del campo a partir de sus partes. */
function armarMonto({ negativo, entero, decimales, comaDecimal }: MontoPartido): string {
  const signo = negativo ? '-' : ''
  if (entero === '' && decimales === '') {
    // La coma sola deja seguir escribiendo: "," → "0," → "0,5".
    return comaDecimal ? `${signo}0,` : signo
  }
  const parteEntera = agruparMiles(entero === '' ? '0' : entero)
  const parteDecimal = decimales === '' ? (comaDecimal ? ',' : '') : `,${decimales}`
  return `${signo}${parteEntera}${parteDecimal}`
}

/**
 * Lo que el usuario escribió o pegó, en la forma visible del campo: `"1500000"` →
 * `"1.500.000"`, `"80000,5"` → `"80.000,5"`. Un punto tecleado se ignora (es de miles)
 * y la coma es el único separador decimal, con máximo dos. Una pegada con más de una
 * coma (`"1,500,000"`) se lee como formato inglés. Se conserva el signo menos para el
 * saldo inicial de una cuenta; con `permitirNegativo: false` se ignora.
 */
export function formatearMontoAlEscribir(
  texto: string,
  opciones: { permitirNegativo?: boolean } = {},
): string {
  const partes = partirMonto(texto)
  if (opciones.permitirNegativo === false) {
    partes.negativo = false
  }
  return armarMonto(partes)
}

/**
 * Dónde dejar el cursor cuando el campo cambia `texto` (lo que quedó tras la tecla o la
 * pegada, con el cursor en `cursor`) por `visible`: detrás de las mismas cifras que tenía a
 * su izquierda, para que los puntos de miles que se mueven no lo manden al final.
 */
export function cursorTrasFormatear(
  texto: string,
  cursor: number,
  visible: string,
  edicion: { tipo?: string; dato?: string | null } = {},
): number {
  if (cursor >= texto.length || pareceIngles(texto)) {
    return visible.length
  }

  const antes = texto.slice(0, cursor)
  const coma = texto.indexOf(',')
  const finDeEnteros = coma === -1 ? texto.length : coma
  const enteros = soloDigitos(texto.slice(0, finDeEnteros))
  const cerosQuitados = enteros.length - enteros.replace(/^0+(?=\d)/, '').length
  let cifras = Math.max(0, soloDigitos(antes.slice(0, finDeEnteros)).length - cerosQuitados)
  if (coma !== -1 && coma < cursor) {
    const ceroAgregado = enteros === '' ? 1 : 0
    cifras += ceroAgregado + 1 + soloDigitos(antes.slice(coma + 1)).length
  }
  if (visible.startsWith('-') && antes.includes('-')) {
    cifras += 1
  }

  let posicion = 0
  while (cifras > 0 && posicion < visible.length) {
    if (visible[posicion] !== '.') {
      cifras -= 1
    }
    posicion += 1
  }

  // Suprimir o teclear un punto lo salta; si no, el cursor se quedaría atascado delante.
  const saltaElPunto = edicion.tipo === 'deleteContentForward' || edicion.dato === '.'
  return saltaElPunto && visible[posicion] === '.' ? posicion + 1 : posicion
}

/**
 * El texto visible del campo, listo para la API: `"80.000,5"` → `"80000.50"`. Con dos
 * decimales siempre; `""` se queda vacío para que el formulario decida el valor por defecto.
 */
export function montoParaAPI(texto: string): string {
  const { negativo, entero, decimales } = partirMonto(texto)
  if (entero === '' && decimales === '') {
    return ''
  }
  const parteEntera = entero === '' ? '0' : entero
  return `${negativo ? '-' : ''}${parteEntera}.${(decimales + '00').slice(0, 2)}`
}

/**
 * El monto que manda la API (`"80000.50"`) en la forma visible del campo:
 * `"80.000,50"`. Sin los centavos si son cero, como `formatearCOP`.
 */
export function montoDesdeAPI(monto: string): string {
  const negativo = Number(monto) < 0
  const [entero = '0', decimales = ''] = monto.replace('-', '').split('.')
  const digitos = soloDigitos(entero) || '0'
  const centavos = soloDigitos(decimales).slice(0, 2)
  const conCentavos = centavos === '' || centavos === '00' ? '' : centavos.padEnd(2, '0')
  return armarMonto({
    negativo,
    entero: digitos,
    decimales: conCentavos,
    comaDecimal: conCentavos !== '',
  })
}

/** `true` si el monto visible se pasa de `MONTO_MAXIMO` y la API lo rechazaría. */
export function montoExcedeMaximo(texto: string): boolean {
  const monto = montoParaAPI(texto)
  return monto !== '' && Math.abs(Number(monto)) > MONTO_MAXIMO
}
