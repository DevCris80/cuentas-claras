/**
 * Las operaciones que se escriben en un campo de monto (`"10.000−8.000"`): cómo se forman
 * tecla a tecla y cuánto dan. Las cuentas son exactas (fracciones de `BigInt`), sin punto
 * flotante, y solo el resultado se redondea a centavos. Reglas en `docs/diseno.md`.
 */
import {
  aCentavos,
  cursorTrasFormatear,
  deCentavos,
  formatearMontoAlEscribir,
  MONTO_MAXIMO,
  montoDesdeAPI,
  montoExcedeMaximo,
  montoParaAPI,
} from './dinero.ts'

export type Operador = '+' | '−' | '×' | '÷'
export type Tecla = '0' | '1' | '2' | '3' | '4' | '5' | '6' | '7' | '8' | '9' | ',' | 'borrar' | 'limpiar' | Operador

interface Opciones {
  /** El monto puede ser negativo (solo el saldo inicial de una cuenta). */
  permitirNegativo?: boolean
}

/**
 * Los signos entre números. El `-` corto no está: en la forma visible solo queda como signo
 * del primer número; la resta es `−`.
 */
const SIGNO = /[+−×÷]/
const SIGNOS = /([+−×÷])/

/** Lo tecleado en PC, con los signos que se muestran. Cambia de a un carácter por otro. */
function conSignos(texto: string): string {
  return texto.replace(/[*xX]/g, '×').replace(/\//g, '÷').replace(/-/g, '−')
}

/** Separa el signo del primer número (`−` al principio) del resto de la operación. */
function partir(texto: string): { negativo: boolean; resto: string } {
  const inicio = /^[\s$]*−/.exec(texto)
  return inicio
    ? { negativo: true, resto: texto.slice(inicio[0].length) }
    : { negativo: false, resto: texto }
}

/**
 * La forma visible de lo escrito: cada número como en `formatearMontoAlEscribir` y entre dos
 * números un solo signo, el último que se escribió.
 */
export function formatearExpresionAlEscribir(texto: string, opciones: Opciones = {}): string {
  const { negativo, resto } = partir(conSignos(texto))
  // Sin operación es un monto a secas, con sus reglas de siempre.
  if (!SIGNO.test(resto)) {
    return formatearMontoAlEscribir(texto.replace(/−/g, '-'), {
      permitirNegativo: opciones.permitirNegativo ?? false,
    })
  }
  const signo = negativo && opciones.permitirNegativo ? '-' : ''
  let visible = ''
  let pendiente = ''
  resto.split(SIGNOS).forEach((parte, i) => {
    if (i % 2 === 1) {
      if (visible !== '') pendiente = parte
      return
    }
    const numero = formatearMontoAlEscribir(parte, { permitirNegativo: false })
    if (numero === '') return
    visible += pendiente + numero
    pendiente = ''
  })
  return signo + visible + pendiente
}

/** `cursorTrasFormatear` para una operación: el cursor se queda dentro de su número. */
export function cursorTrasFormatearExpresion(
  texto: string,
  cursor: number,
  visible: string,
  opciones: Opciones = {},
  edicion: { tipo?: string; dato?: string | null } = {},
): number {
  const signos = conSignos(texto)
  if (!SIGNO.test(partir(signos).resto)) {
    return cursorTrasFormatear(texto, cursor, visible, edicion)
  }
  if (cursor >= texto.length) return visible.length

  // El número donde está el cursor va desde el signo anterior hasta el siguiente.
  let desde = cursor
  while (desde > 0 && !SIGNO.test(signos[desde - 1] ?? '')) desde -= 1
  let hasta = cursor
  while (hasta < texto.length && !SIGNO.test(signos[hasta] ?? '')) hasta += 1

  const antes = formatearExpresionAlEscribir(texto.slice(0, desde), opciones)
  const numero = texto.slice(desde, hasta)
  const dentro = cursorTrasFormatear(
    numero,
    cursor - desde,
    formatearMontoAlEscribir(numero, { permitirNegativo: false }),
    edicion,
  )
  return Math.min(visible.length, antes.length + dentro)
}

/** `true` si alguno de los números se pasa de `MONTO_MAXIMO`. */
export function expresionExcedeMaximo(expresion: string): boolean {
  return expresion.split(SIGNOS).some((parte, i) => i % 2 === 0 && montoExcedeMaximo(parte))
}

export function tieneOperacion(expresion: string): boolean {
  return SIGNO.test(expresion)
}

/** Lo que queda al pulsar `tecla` en la digitadora. */
export function pulsarTecla(expresion: string, tecla: Tecla, opciones: Opciones = {}): string {
  // Mantener oprimido «borrar».
  if (tecla === 'limpiar') return ''
  const terminaEnSigno = SIGNO.test(expresion.slice(-1))
  let texto: string
  if (tecla === 'borrar') {
    texto = expresion.slice(0, -1)
  } else if (SIGNO.test(tecla)) {
    if (expresion === '') return tecla === '−' && opciones.permitirNegativo ? '-' : ''
    if (expresion === '-') return expresion
    texto = expresion.slice(0, terminaEnSigno || expresion.endsWith(',') ? -1 : undefined) + tecla
  } else {
    if (tecla === ',' && expresion.split(SIGNOS).at(-1)?.includes(',')) return expresion
    texto = expresion + tecla
  }
  const siguiente = formatearExpresionAlEscribir(texto, opciones)
  return expresionExcedeMaximo(siguiente) ? expresion : siguiente
}

/** Una cantidad exacta de pesos. `abajo` siempre es positivo. */
interface Fraccion {
  arriba: bigint
  abajo: bigint
}

/** El valor de la operación en centavos, o `null` si divide por cero. */
function calcular(expresion: string): bigint | null {
  const partes = expresion.split(SIGNOS)
  // Una operación sin terminar vale lo que ya está completo.
  if (partes.at(-1) === '') partes.splice(-2)
  const numero = (texto = ''): Fraccion => ({
    arriba: aCentavos(montoParaAPI(texto) || '0'),
    abajo: 100n,
  })

  // Primero × y ÷, que se van juntando en `termino`; los términos se suman o restan.
  let total: Fraccion = { arriba: 0n, abajo: 1n }
  let resta = false
  let termino = numero(partes[0])
  const sumarTermino = () => {
    const arriba = resta ? -termino.arriba : termino.arriba
    total = {
      arriba: total.arriba * termino.abajo + arriba * total.abajo,
      abajo: total.abajo * termino.abajo,
    }
  }
  for (let i = 1; i < partes.length; i += 2) {
    const signo = partes[i]
    const siguiente = numero(partes[i + 1])
    if (signo === '×') {
      termino = {
        arriba: termino.arriba * siguiente.arriba,
        abajo: termino.abajo * siguiente.abajo,
      }
    } else if (signo === '÷') {
      if (siguiente.arriba === 0n) return null
      termino = {
        arriba: termino.arriba * siguiente.abajo,
        abajo: termino.abajo * siguiente.arriba,
      }
    } else {
      sumarTermino()
      resta = signo === '−'
      termino = siguiente
    }
  }
  sumarTermino()

  // A centavos, con el medio centavo hacia arriba.
  const absoluto = total.arriba < 0n ? -total.arriba : total.arriba
  const centavos = (absoluto * 200n + total.abajo) / (total.abajo * 2n)
  return total.arriba < 0n ? -centavos : centavos
}

export interface MontoResuelto {
  /** El monto visible que se guarda; `''` si la operación no sirve. */
  monto: string
  /** Lo que se muestra en grande, aunque no sirva (un negativo). */
  resultado: string
  error: string | null
}

/** Cuánto vale lo escrito. Sin operación es el mismo texto. */
export function resolverMonto(expresion: string, opciones: Opciones = {}): MontoResuelto {
  if (!tieneOperacion(expresion)) {
    return { monto: expresion, resultado: expresion, error: null }
  }
  const centavos = calcular(expresion)
  if (centavos === null) {
    return { monto: '', resultado: '', error: 'No se puede dividir por cero.' }
  }
  const resultado = montoDesdeAPI(deCentavos(centavos))
  const error =
    centavos < 0n && !opciones.permitirNegativo
      ? 'El resultado no puede ser negativo.'
      : Math.abs(Number(deCentavos(centavos))) > MONTO_MAXIMO
        ? 'El resultado es demasiado grande.'
        : null
  return { monto: error ? '' : resultado, resultado, error }
}

/** La operación que va bajo el resultado: `"10.000 − 8.000 ="`; `''` si no hay. */
export function textoDeOperacion(expresion: string): string {
  if (!tieneOperacion(expresion)) return ''
  const texto = expresion.replace(/[+−×÷]/g, ' $& ').trimEnd()
  return SIGNO.test(expresion.slice(-1)) ? texto : `${texto} =`
}
