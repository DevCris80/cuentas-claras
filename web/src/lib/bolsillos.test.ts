import assert from 'node:assert/strict'
import { test } from 'node:test'

import { bolsilloPreseleccionado } from './bolsillos.ts'

const bolsillo = (id: string, nombre: string, categoria_id: string, cuenta_ids: string[]) => ({
  id,
  nombre,
  categoria_id,
  cuenta_ids,
})
const BOLSILLOS = [
  bolsillo('propia', 'Comida propia', 'comida', ['banco']),
  bolsillo('papas', 'Comida de mis papás', 'comida', ['efectivo', 'banco']),
  bolsillo('ocio', 'Ocio', 'ocio', ['tarjeta']),
]

test('elige el de la categoría que tiene la cuenta como sugerida', () => {
  assert.equal(bolsilloPreseleccionado('comida', 'efectivo', BOLSILLOS), 'papas')
})

test('si coinciden varios, el primero por nombre', () => {
  assert.equal(bolsilloPreseleccionado('comida', 'banco', BOLSILLOS), 'papas')
})

test('ninguno si la cuenta no coincide o la categoría no tiene bolsillos', () => {
  assert.equal(bolsilloPreseleccionado('comida', 'tarjeta', BOLSILLOS), null)
  assert.equal(bolsilloPreseleccionado('transporte', 'efectivo', BOLSILLOS), null)
})
