import assert from 'node:assert/strict'
import { test } from 'node:test'

import { cruceDeUmbral } from './presupuestos.ts'

test('avisa al cruzar el 80 % o el 100 %', () => {
  assert.equal(cruceDeUmbral('bien', 'cerca'), 'cerca')
  assert.equal(cruceDeUmbral('cerca', 'excedido'), 'excedido')
  assert.equal(cruceDeUmbral('bien', 'excedido'), 'excedido')
})

test('también con los estados de un Bolsillo', () => {
  assert.equal(cruceDeUmbral('bien', 'cerca'), 'cerca')
  assert.equal(cruceDeUmbral('cerca', 'agotado'), 'agotado')
  assert.equal(cruceDeUmbral('agotado', 'agotado'), null)
  assert.equal(cruceDeUmbral('agotado', 'cerca'), null)
})

test('no repite el aviso si sigue igual, ni avisa si bajó', () => {
  for (const [antes, despues] of [
    ['bien', 'bien'],
    ['cerca', 'cerca'],
    ['excedido', 'excedido'],
    ['excedido', 'cerca'],
    ['excedido', 'bien'],
    ['cerca', 'bien'],
  ] as const) {
    assert.equal(cruceDeUmbral(antes, despues), null, `${antes} → ${despues}`)
  }
})
