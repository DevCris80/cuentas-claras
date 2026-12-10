import assert from 'node:assert/strict'
import { test } from 'node:test'

import { esElMismoPeriodo, esteAnio, esteMes, mesPasado } from './periodos.ts'

test('esteMes va del día 1 al último día del mes en curso', () => {
  assert.deepEqual(esteMes(new Date(2026, 3, 15)), { desde: '2026-04-01', hasta: '2026-04-30' })
  assert.deepEqual(esteMes(new Date(2026, 11, 31)), { desde: '2026-12-01', hasta: '2026-12-31' })
})

test('mesPasado en enero es diciembre del año anterior', () => {
  assert.deepEqual(mesPasado(new Date(2027, 0, 15)), { desde: '2026-12-01', hasta: '2026-12-31' })
})

test('el último día de febrero respeta los años bisiestos', () => {
  assert.equal(esteMes(new Date(2028, 1, 10)).hasta, '2028-02-29')
  assert.equal(esteMes(new Date(2027, 1, 10)).hasta, '2027-02-28')
  assert.equal(mesPasado(new Date(2028, 2, 1)).hasta, '2028-02-29')
})

test('esteAnio va del 1 de enero al 31 de diciembre', () => {
  assert.deepEqual(esteAnio(new Date(2026, 5, 20)), { desde: '2026-01-01', hasta: '2026-12-31' })
})

test('esElMismoPeriodo compara las dos fechas', () => {
  const abril = { desde: '2026-04-01', hasta: '2026-04-30' }
  assert.equal(esElMismoPeriodo(abril, { ...abril }), true)
  assert.equal(esElMismoPeriodo(abril, { ...abril, hasta: '2026-04-29' }), false)
})
