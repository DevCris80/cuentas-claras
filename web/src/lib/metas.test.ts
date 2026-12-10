import assert from 'node:assert/strict'
import { test } from 'node:test'

import { abonoMensualSugerido, estadoDeMeta } from './metas.ts'

const meta = (avance: string, fecha_objetivo: string | null = null) => ({
  monto_objetivo: '1000000.00',
  avance,
  fecha_objetivo,
})

test('está cumplida cuando el avance alcanza el objetivo, aunque la fecha haya pasado', () => {
  assert.equal(estadoDeMeta(meta('1000000.00'), '2026-12-10'), 'cumplida')
  assert.equal(estadoDeMeta(meta('1200000.00', '2026-01-01'), '2026-12-10'), 'cumplida')
})

test('está vencida desde el día siguiente a la fecha objetivo', () => {
  assert.equal(estadoDeMeta(meta('999999.99', '2026-12-09'), '2026-12-10'), 'vencida')
  assert.equal(estadoDeMeta(meta('0.00', '2026-12-10'), '2026-12-10'), 'en_curso')
  assert.equal(estadoDeMeta(meta('0.00'), '2026-12-10'), 'en_curso')
})

test('reparte lo que falta entre los meses que quedan, redondeando hacia arriba al peso', () => {
  // De diciembre de 2026 a marzo de 2027 hay 3 meses: 1.000.000 / 3 = 333.333,33…
  assert.equal(abonoMensualSugerido(meta('0.00', '2027-03-01'), '2026-12-10'), '333334')
  assert.equal(abonoMensualSugerido(meta('400000.00', '2027-03-31'), '2026-12-10'), '200000')
})

test('si la fecha es de este mes, hay que abonar todo lo que falta', () => {
  assert.equal(abonoMensualSugerido(meta('250000.50', '2026-12-31'), '2026-12-10'), '750000')
})

test('no sugiere nada sin fecha, vencida o cumplida', () => {
  assert.equal(abonoMensualSugerido(meta('0.00'), '2026-12-10'), null)
  assert.equal(abonoMensualSugerido(meta('0.00', '2026-12-09'), '2026-12-10'), null)
  assert.equal(abonoMensualSugerido(meta('1000000.00', '2027-03-01'), '2026-12-10'), null)
})

test('un ahorro sin meta sigue en curso y no sugiere abono mensual', () => {
  const sinMeta = { monto_objetivo: null, avance: '2500000.00', fecha_objetivo: null }
  assert.equal(estadoDeMeta(sinMeta, '2026-12-10'), 'en_curso')
  assert.equal(abonoMensualSugerido(sinMeta, '2026-12-10'), null)
})
