import type { components } from '../api/schema'
import {
  aCentavos,
  deCentavos,
  formatearCOP,
  montoDesdeAPI,
  montoParaAPI,
} from './dinero.ts'
import type { Color } from './paleta'

export type TipoDeDeuda = components['schemas']['TipoDeDeuda']
export type DeudaLeida = components['schemas']['DeudaLeida']

export interface ValoresDeDeuda {
  nombre: string
  tipo_deuda: TipoDeDeuda
  /** El saldo se escribe como monto positivo adeudado; se envía negativo. */
  saldo_inicial: string
  fecha_saldo_inicial: string
  color: Color
  /** Tasa E.A. en porcentaje visible (`24,5`); la API la guarda como fracción. */
  tasa_ea: string
  cuota: string
  dia_de_pago: string
  dia_de_corte: string
  cuota_de_manejo: string
}

export type AccionDeDeuda = 'abono' | 'gasto'

/** Una `Cuenta` de dinero (digital o efectivo), a diferencia de una `Deuda`. */
export function esCuentaDeDinero(cuenta: { tipo: string }): boolean {
  return cuenta.tipo === 'digital' || cuenta.tipo === 'efectivo'
}

/** Lo que se puede registrar en una `Deuda`: solo la tarjeta de crédito admite gastos. */
export function accionesDeDeuda(tipo: TipoDeDeuda): readonly AccionDeDeuda[] {
  return tipo === 'tarjeta_de_credito' ? ['abono', 'gasto'] : ['abono']
}

/** La acción con que abre el registro: la tarjeta obliga a elegir si no hay una preferida. */
export function accionInicialDeDeuda(
  tipo: TipoDeDeuda,
  preferida?: AccionDeDeuda,
): AccionDeDeuda | '' {
  if (tipo !== 'tarjeta_de_credito') return 'abono'
  return preferida ?? ''
}

/** Los tres tipos de `Deuda`, en el orden en que se agrupan en la lista. */
export const TIPOS_DE_DEUDA: { tipo: TipoDeDeuda; nombre: string }[] = [
  { tipo: 'tarjeta_de_credito', nombre: 'Tarjetas de crédito' },
  { tipo: 'prestamo_bancario', nombre: 'Préstamos bancarios' },
  { tipo: 'prestamo_personal', nombre: 'Préstamos personales' },
]

export function nombreDeTipoDeDeuda(tipo: TipoDeDeuda): string {
  return TIPOS_DE_DEUDA.find((t) => t.tipo === tipo)?.nombre ?? tipo
}

/** `"0.245"` → `"24,5 %"`. La API guarda la tasa E.A. como fracción. */
export function formatearTasa(tasa: string): string {
  const porcentaje = new Intl.NumberFormat('es-CO', { maximumFractionDigits: 2 }).format(
    Number(tasa) * 100,
  )
  return `${porcentaje} %`
}

/** Las condiciones que el usuario configuró, para mostrarlas tal cual en una línea. */
export function condicionesDeDeuda(deuda: DeudaLeida): string[] {
  return [
    deuda.tasa_ea != null && `Tasa E.A. ${formatearTasa(deuda.tasa_ea)}`,
    deuda.cuota != null && `Cuota ${formatearCOP(deuda.cuota)}`,
    deuda.dia_de_pago != null && `Paga el día ${deuda.dia_de_pago}`,
    deuda.dia_de_corte != null && `Corte el día ${deuda.dia_de_corte}`,
    deuda.cuota_de_manejo != null && `Cuota de manejo ${formatearCOP(deuda.cuota_de_manejo)}`,
  ].filter((condicion): condicion is string => Boolean(condicion))
}

function montoOpcional(texto: string): string | null {
  const monto = montoParaAPI(texto)
  return monto === '' ? null : monto
}

function diaOpcional(texto: string): number | null {
  return texto.trim() === '' ? null : Number(texto)
}

/** El cuerpo que espera la API, con el saldo negativo y la tasa como fracción. */
export function cuerpoDeDeuda(
  valores: ValoresDeDeuda,
): components['schemas']['DeudaNueva'] {
  const saldo = montoParaAPI(valores.saldo_inicial).replace('-', '')
  return {
    nombre: valores.nombre.trim(),
    tipo_deuda: valores.tipo_deuda,
    saldo_inicial: saldo === '' ? '0' : `-${saldo}`,
    fecha_saldo_inicial: valores.fecha_saldo_inicial,
    color: valores.color,
    tasa_ea:
      valores.tasa_ea.trim() === ''
        ? null
        : (Number(valores.tasa_ea.replace(',', '.')) / 100).toFixed(6),
    cuota: montoOpcional(valores.cuota),
    dia_de_pago: diaOpcional(valores.dia_de_pago),
    dia_de_corte:
      valores.tipo_deuda === 'tarjeta_de_credito' ? diaOpcional(valores.dia_de_corte) : null,
    cuota_de_manejo:
      valores.tipo_deuda === 'tarjeta_de_credito'
        ? montoOpcional(valores.cuota_de_manejo)
        : null,
  }
}

/** Más allá de 100 años no vale la pena simular. */
const MESES_MAXIMOS = 1200

/**
 * En cuántos meses se paga `deuda` abonando `pago` cada mes, y cuánto se va en intereses
 * según la tasa E.A. (fracción). `null` si el pago no cubre los intereses, y
 * `'mas_de_un_siglo'` si los cubre pero tarda demasiado. Sin tasa no
 * hay intereses que calcular: `intereses` es `null`. Es una estimación, en pesos con decimales.
 */
export function proyectarDeuda(
  deuda: number,
  pago: number,
  tasaEa: number | null,
): { meses: number; intereses: number | null } | 'mas_de_un_siglo' | null {
  const tasa = tasaEa === null ? 0 : (1 + tasaEa) ** (1 / 12) - 1
  if (tasa === 0) {
    return { meses: Math.ceil(deuda / pago), intereses: tasaEa === null ? null : 0 }
  }
  if (pago <= deuda * tasa) return null
  let saldo = deuda
  let intereses = 0
  for (let meses = 1; meses <= MESES_MAXIMOS; meses++) {
    const interes = saldo * tasa
    intereses += interes
    saldo += interes - pago
    if (saldo <= 0) return { meses, intereses }
  }
  return 'mas_de_un_siglo'
}

/** Lo que hace falta de una `Cuenta` para saber cuánto se le puede pagar. */
interface CuentaPagable {
  tipo: string
  saldo: string
  fecha_saldo_inicial: string
}

/** Lo que el registro que se edita ya le hizo a la cuenta: positivo si entró plata. */
export interface EfectoAnterior {
  efecto: string
  fecha: string
}

/** Lo que ya contaba en el saldo: lo anterior al saldo inicial no lo cambió. */
function yaContado(cuenta: CuentaPagable, anterior?: EfectoAnterior): bigint {
  return anterior && anterior.fecha >= cuenta.fecha_saldo_inicial
    ? aCentavos(anterior.efecto)
    : 0n
}

/**
 * Por qué no se puede hacer ese pago a una `Deuda` (transferencia que entra o ingreso), o
 * `null` si se puede. El tope es lo que se debe sin contar el pago que se está editando;
 * editarlo sin subirlo se permite aunque la deuda ya esté pagada de más.
 */
export function errorDePago(
  cuenta: CuentaPagable,
  pago: { monto: string; fecha: string },
  anterior?: EfectoAnterior,
): string | null {
  if (cuenta.tipo !== 'deuda' || pago.fecha < cuenta.fecha_saldo_inicial) return null
  const contado = yaContado(cuenta, anterior)
  const debe = contado - aCentavos(cuenta.saldo)
  const tope = contado > debe ? contado : debe
  if (aCentavos(pago.monto) <= tope) return null
  if (debe <= 0n) return 'Esta deuda ya está al día'
  // `formatearCOP` separa el «$» con un espacio duro; el mensaje es el mismo de la API.
  return `Solo debes ${formatearCOP(deCentavos(debe)).replace(/\u00a0/g, ' ')}`
}

/**
 * Lo que escribe «Saldo actual» en el campo del monto: el saldo de la cuenta o, en una
 * `Deuda`, lo que se debe (contando de vuelta el pago que se edita). `null` si no hay nada.
 */
export function saldoParaCampo(cuenta: CuentaPagable, anterior?: EfectoAnterior): string | null {
  let centavos = aCentavos(cuenta.saldo)
  if (cuenta.tipo === 'deuda') {
    const contado = yaContado(cuenta, anterior)
    const debe = contado - centavos
    // El mismo tope de `errorDePago`: lo que escribe el botón siempre se puede guardar.
    centavos = contado > debe ? contado : debe
  }
  return centavos > 0n ? montoDesdeAPI(deCentavos(centavos)) : null
}
