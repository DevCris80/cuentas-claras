import assert from 'node:assert/strict'
import { test } from 'node:test'

import {
  cursorTrasFormatear,
  formatearMontoAlEscribir,
  montoDesdeAPI,
  montoExcedeMaximo,
  montoParaAPI,
  sumarMontos,
} from './dinero.ts'

test('formatearMontoAlEscribir pone los puntos de miles mientras se escribe', () => {
  assert.equal(formatearMontoAlEscribir('1500000'), '1.500.000')
  assert.equal(formatearMontoAlEscribir('80000,5'), '80.000,5')
  assert.equal(formatearMontoAlEscribir('80000,50'), '80.000,50')
})

test('formatearMontoAlEscribir ignora el punto y usa la coma decimal', () => {
  assert.equal(formatearMontoAlEscribir('1500000.'), '1.500.000')
  assert.equal(formatearMontoAlEscribir('80.000,50'), '80.000,50')
  assert.equal(formatearMontoAlEscribir('80000,555'), '80.000,55', 'máximo 2 decimales')
  assert.equal(formatearMontoAlEscribir('80000,5,5'), '80.000,55', 'sobra una coma')
})

test('formatearMontoAlEscribir acepta las pegadas', () => {
  assert.equal(formatearMontoAlEscribir('1.500.000'), '1.500.000')
  // Más de una coma es formato inglés: las comas son de miles.
  assert.equal(formatearMontoAlEscribir('1,500,000'), '1.500.000')
  assert.equal(formatearMontoAlEscribir('1,500,000.50'), '1.500.000,50')
  assert.equal(formatearMontoAlEscribir('$ 1.500.000'), '1.500.000')
})

test('formatearMontoAlEscribir reconoce el formato inglés con signo o pesos', () => {
  assert.equal(formatearMontoAlEscribir('$ 1,500,000'), '1.500.000')
  assert.equal(formatearMontoAlEscribir('$ 1,500,000.50'), '1.500.000,50')
  assert.equal(formatearMontoAlEscribir('-1,500,000'), '-1.500.000')
})

test('formatearMontoAlEscribir conserva la coma recién tecleada', () => {
  assert.equal(formatearMontoAlEscribir('80000,'), '80.000,')
  assert.equal(formatearMontoAlEscribir('80.000,'), '80.000,')
})

test('formatearMontoAlEscribir deja el campo como estaba si no hay cifras', () => {
  assert.equal(formatearMontoAlEscribir(''), '')
  assert.equal(formatearMontoAlEscribir('abc'), '')
  assert.equal(formatearMontoAlEscribir(','), '0,')
  assert.equal(formatearMontoAlEscribir('007'), '7')
  assert.equal(formatearMontoAlEscribir(',5'), '0,5')
})

test('formatearMontoAlEscribir respeta el signo menos del saldo inicial', () => {
  assert.equal(formatearMontoAlEscribir('-'), '-', 'deja escribir el signo primero')
  assert.equal(formatearMontoAlEscribir('-80000'), '-80.000')
  assert.equal(formatearMontoAlEscribir('-80000,5'), '-80.000,5')
})

test('formatearMontoAlEscribir puede ignorar el signo menos', () => {
  assert.equal(formatearMontoAlEscribir('-80000', { permitirNegativo: false }), '80.000')
  assert.equal(formatearMontoAlEscribir('-', { permitirNegativo: false }), '')
})

test('montoParaAPI entrega el texto decimal que espera la API', () => {
  assert.equal(montoParaAPI('1.500.000'), '1500000.00')
  assert.equal(montoParaAPI('80.000,5'), '80000.50')
  assert.equal(montoParaAPI('80.000,50'), '80000.50')
  assert.equal(montoParaAPI('-80.000,5'), '-80000.50')
  assert.equal(montoParaAPI('1,500,000'), '1500000.00')
  assert.equal(montoParaAPI('0'), '0.00')
  assert.equal(montoParaAPI('80.000,'), '80000.00')
  assert.equal(montoParaAPI('$ 1,500,000.50'), '1500000.50')
  assert.equal(montoParaAPI(''), '')
  assert.equal(montoParaAPI('-'), '')
})

test('montoDesdeAPI carga un monto guardado con formato', () => {
  assert.equal(montoDesdeAPI('1500000.00'), '1.500.000')
  assert.equal(montoDesdeAPI('80000.50'), '80.000,50')
  assert.equal(montoDesdeAPI('80000.5'), '80.000,50')
  assert.equal(montoDesdeAPI('-80000.50'), '-80.000,50')
  assert.equal(montoDesdeAPI('0.00'), '0')
  assert.equal(montoDesdeAPI('1500000'), '1.500.000')
})

test('montoExcedeMaximo respeta MONTO_MAXIMO', () => {
  assert.equal(montoExcedeMaximo('999.999.999.999,99'), false)
  assert.equal(montoExcedeMaximo('-999.999.999.999,99'), false)
  assert.equal(montoExcedeMaximo('1.000.000.000.000'), true)
  assert.equal(montoExcedeMaximo('-1.000.000.000.000'), true)
  assert.equal(montoExcedeMaximo(''), false)
  assert.equal(montoExcedeMaximo('-'), false)
})

/** `|` marca el cursor: aplica el formato a lo tecleado y muestra dónde queda. */
function teclear(conCursor: string, edicion?: { tipo?: string; dato?: string }): string {
  const cursor = conCursor.indexOf('|')
  const texto = conCursor.replace('|', '')
  const visible = formatearMontoAlEscribir(texto)
  const posicion = cursorTrasFormatear(texto, cursor, visible, edicion)
  return `${visible.slice(0, posicion)}|${visible.slice(posicion)}`
}

test('cursorTrasFormatear mantiene el cursor al insertar o borrar en medio', () => {
  assert.equal(teclear('1234|.500.000'), '1.234|.500.000')
  assert.equal(teclear('1.2|00'), '1.2|00')
  assert.equal(teclear('1.|00'), '1|00')
  assert.equal(teclear('|.500.000'), '|500.000')
  assert.equal(teclear('1500000|'), '1.500.000|')
})

test('cursorTrasFormatear no se atasca en los puntos de miles', () => {
  assert.equal(teclear('1|500.000', { tipo: 'deleteContentBackward' }), '1|.500.000')
  assert.equal(teclear('1|500.000', { tipo: 'deleteContentForward' }), '1.|500.000')
  assert.equal(teclear('1.|.500.000', { dato: '.' }), '1.|500.000')
})

test('cursorTrasFormatear cuenta los ceros que se ponen o se quitan y la coma', () => {
  assert.equal(teclear(',|'), '0,|')
  assert.equal(teclear('0|7'), '|7')
  assert.equal(teclear('80,1|55'), '80,1|5')
  assert.equal(teclear('80,5,|5'), '80,5|5')
  assert.equal(teclear('-1234|.000'), '-1.234|.000')
})

test('sumarMontos suma los montos de la API sin perder centavos', () => {
  assert.equal(sumarMontos(['1500000.00', '80000.50']), '1580000.50')
  // Con números de punto flotante 0,10 + 0,20 da 0,30000000000000004.
  assert.equal(sumarMontos(['0.10', '0.20']), '0.30')
  assert.equal(sumarMontos(['999999999999.99', '999999999999.99']), '1999999999999.98')
})

test('sumarMontos resta los negativos y da cero sin montos', () => {
  assert.equal(sumarMontos(['100000.00', '-250000.50']), '-150000.50')
  assert.equal(sumarMontos(['-0.50', '0.20']), '-0.30')
  assert.equal(sumarMontos([]), '0.00')
})
