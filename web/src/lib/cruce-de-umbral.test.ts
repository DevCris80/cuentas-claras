import assert from 'node:assert/strict'
import { test } from 'node:test'

import { cruceDeUmbral } from './bolsillos.ts'

test('avisa al cruzar el 80 % o el 100 %', () => {
  assert.equal(cruceDeUmbral('bien', 'cerca'), 'cerca')
  assert.equal(cruceDeUmbral('cerca', 'agotado'), 'agotado')
  assert.equal(cruceDeUmbral('bien', 'agotado'), 'agotado')
})

test('no repite el aviso si sigue igual, ni avisa si bajó', () => {
  for (const [antes, despues] of [
    ['bien', 'bien'],
    ['cerca', 'cerca'],
    ['agotado', 'agotado'],
    ['agotado', 'cerca'],
    ['agotado', 'bien'],
    ['cerca', 'bien'],
  ] as const) {
    assert.equal(cruceDeUmbral(antes, despues), null, `${antes} → ${despues}`)
  }
})
