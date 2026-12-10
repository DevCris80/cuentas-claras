import assert from 'node:assert/strict'
import { test } from 'node:test'

import { hexDeCodigo, hexDeMatiz, matizDeHex } from './colores.ts'

test('arma el hex que la API acepta', () => {
  assert.equal(hexDeMatiz(0, 100), '#e60000')
  assert.equal(hexDeMatiz(120, 100), '#00e600')
  assert.equal(hexDeMatiz(240, 0), '#737373')
})

test('lee de un hex el matiz y la intensidad con que se armó', () => {
  for (const matiz of [0, 45, 200, 315]) {
    const leido = matizDeHex(hexDeMatiz(matiz, 60))
    assert.ok(Math.abs(leido.matiz - matiz) <= 1, `matiz ${matiz}: ${leido.matiz}`)
    assert.ok(Math.abs(leido.intensidad - 60) <= 1)
  }
  assert.deepEqual(matizDeHex('#808080'), { matiz: 0, intensidad: 0 })
})

test('acepta un código en hex o en rgb', () => {
  for (const texto of ['#A1B2C3', 'a1b2c3', 'rgb(161, 178, 195)', '161 178 195']) {
    assert.equal(hexDeCodigo(texto), '#a1b2c3', texto)
  }
  assert.equal(hexDeCodigo('#fa0'), '#ffaa00')
  for (const texto of ['', '#12', 'rojo', 'rgb(256, 0, 0)', '1, 2']) {
    assert.equal(hexDeCodigo(texto), null, texto)
  }
})
