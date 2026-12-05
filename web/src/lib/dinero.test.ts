import assert from 'node:assert/strict'
import { test } from 'node:test'

import {
  formatearMontoAlEscribir,
  montoDesdeAPI,
  montoExcedeMaximo,
  montoParaAPI,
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
