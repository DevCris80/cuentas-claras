import assert from 'node:assert/strict'
import { test } from 'node:test'

import {
  cursorTrasFormatearExpresion,
  expresionExcedeMaximo,
  formatearExpresionAlEscribir,
  pulsarTecla,
  resolverMonto,
  textoDeOperacion,
  type Tecla,
} from './calculadora.ts'

const monto = (expresion: string) => resolverMonto(expresion).monto

function pulsar(teclas: Tecla[], permitirNegativo = false): string {
  return teclas.reduce((expresion, tecla) => pulsarTecla(expresion, tecla, { permitirNegativo }), '')
}

test('resolverMonto respeta la precedencia de × y ÷', () => {
  assert.equal(monto('10.000+2×5.000'), '20.000')
  assert.equal(monto('10.000−8.000÷4'), '8.000')
  assert.equal(monto('12.000+3.500'), '15.500')
})

test('resolverMonto calcula en centavos exactos', () => {
  assert.equal(monto('0,1+0,2'), '0,30')
  assert.equal(monto('999.999.999.999,98+0,01'), '999.999.999.999,99')
  // Sin redondear a mitad de camino: 10.000 ÷ 3 × 3 vuelve a ser 10.000.
  assert.equal(monto('10.000÷3×3'), '10.000')
  assert.equal(monto('10.000÷3'), '3.333,33')
  assert.equal(monto('0,05÷2'), '0,03', 'medio centavo se redondea hacia arriba')
})

test('una operación incompleta vale lo que ya está completo', () => {
  assert.equal(monto('5.000+'), '5.000')
  assert.equal(monto('5.000+2×'), '5.002')
})

test('sin operación, el texto se queda como está', () => {
  for (const texto of ['', '-', '0,', '80.000,5', '-80.000']) {
    assert.deepEqual(resolverMonto(texto, { permitirNegativo: true }), {
      monto: texto,
      resultado: texto,
      error: null,
    })
  }
})

test('un resultado negativo solo se acepta donde el monto puede serlo', () => {
  assert.deepEqual(resolverMonto('5.000−8.000'), {
    monto: '',
    resultado: '-3.000',
    error: 'El resultado no puede ser negativo.',
  })
  assert.equal(resolverMonto('5.000−8.000', { permitirNegativo: true }).monto, '-3.000')
  assert.equal(resolverMonto('-5.000+8.000', { permitirNegativo: true }).monto, '3.000')
})

test('dividir por cero o pasarse del máximo no da monto', () => {
  assert.equal(resolverMonto('5÷0').error, 'No se puede dividir por cero.')
  assert.equal(resolverMonto('5÷0').monto, '')
  assert.equal(resolverMonto('999.999×9.999.999').error, 'El resultado es demasiado grande.')
  assert.equal(resolverMonto('999.999×9.999.999').monto, '')
})

test('formatearExpresionAlEscribir agrupa cada número y pone los signos', () => {
  assert.equal(formatearExpresionAlEscribir('12000+3500'), '12.000+3.500')
  assert.equal(formatearExpresionAlEscribir('12.000 + 3.500'), '12.000+3.500')
  assert.equal(formatearExpresionAlEscribir('10000-2*5/4x3'), '10.000−2×5÷4×3')
  assert.equal(formatearExpresionAlEscribir('12000+'), '12.000+')
  assert.equal(formatearExpresionAlEscribir('12000,5+,5'), '12.000,5+0,5')
})

test('formatearExpresionAlEscribir deja un solo signo entre números: el último', () => {
  assert.equal(formatearExpresionAlEscribir('5+×3'), '5×3')
  assert.equal(formatearExpresionAlEscribir('+5'), '5')
})

test('el signo menos al principio es del número, no una resta', () => {
  assert.equal(formatearExpresionAlEscribir('-80000', { permitirNegativo: true }), '-80.000')
  assert.equal(formatearExpresionAlEscribir('-80000+5', { permitirNegativo: true }), '-80.000+5')
  assert.equal(formatearExpresionAlEscribir('-80000', { permitirNegativo: false }), '80.000')
  assert.equal(formatearExpresionAlEscribir('$ -1,500,000'), '1.500.000')
})

test('el cursor se queda en su sitio al escribir en medio de una operación', () => {
  const teclear = (conCursor: string) => {
    const cursor = conCursor.indexOf('|')
    const texto = conCursor.replace('|', '')
    const visible = formatearExpresionAlEscribir(texto)
    const posicion = cursorTrasFormatearExpresion(texto, cursor, visible)
    return `${visible.slice(0, posicion)}|${visible.slice(posicion)}`
  }
  assert.equal(teclear('1234|.500+2'), '1.234|.500+2')
  assert.equal(teclear('5+1234|.000'), '5+1.234|.000')
  assert.equal(teclear('5+|3'), '5+|3')
  assert.equal(teclear('5000+3|'), '5.000+3|')
  assert.equal(teclear('1234|.500.000'), '1.234|.500.000')
})

test('expresionExcedeMaximo mira cada número', () => {
  assert.equal(expresionExcedeMaximo('1+999.999.999.999,99'), false)
  assert.equal(expresionExcedeMaximo('1+1.000.000.000.000'), true)
})

test('pulsarTecla arma la operación', () => {
  assert.equal(pulsar(['1', '0', '0', '0', '0', '−', '8', '0', '0', '0']), '10.000−8.000')
  assert.equal(pulsar(['5', ',', '5', ',', '5', '5']), '5,55')
  assert.equal(pulsar(['5', '+', ',', '5']), '5+0,5')
  assert.equal(pulsar(['5', ',', '+', '2']), '5+2')
})

test('pulsarTecla cambia el signo repetido y no empieza con uno', () => {
  assert.equal(pulsar(['5', '+', '×']), '5×')
  assert.equal(pulsar(['+']), '')
  assert.equal(pulsar(['−']), '')
  assert.equal(pulsar(['−', '5'], true), '-5')
  assert.equal(pulsar(['−', '+'], true), '-')
})

test('pulsarTecla borra de a un carácter', () => {
  assert.equal(pulsar(['1', '0', '0', '0', 'borrar']), '100')
  assert.equal(pulsar(['5', '+', 'borrar']), '5')
  assert.equal(pulsar(['5', 'borrar', 'borrar']), '')
})

test('pulsarTecla no deja pasarse del máximo', () => {
  assert.equal(pulsarTecla('999.999.999.999', '9'), '999.999.999.999')
})

test('textoDeOperacion muestra la operación con espacios, como bajo el resultado', () => {
  assert.equal(textoDeOperacion('10.000−8.000'), '10.000 − 8.000 =')
  assert.equal(textoDeOperacion('5.000+'), '5.000 +')
  assert.equal(textoDeOperacion('5.000'), '')
  assert.equal(textoDeOperacion('-5.000'), '')
})

test('limpiar borra toda la operación', () => {
  assert.equal(pulsar(['5', '+', '2', 'limpiar']), '')
  assert.equal(pulsar(['limpiar']), '')
})
