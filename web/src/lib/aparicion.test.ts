import assert from 'node:assert/strict'
import { test } from 'node:test'

import { crearRegistroDeVisitas, pantallaDe } from './aparicion.ts'

test('pantallaDe trata el detalle de cualquier cuenta como una sola pantalla', () => {
  assert.equal(pantallaDe('/cuentas/4f1c9a2e-0000-4000-8000-000000000001'), '/cuentas/:id')
  assert.equal(pantallaDe('/cuentas/otra'), '/cuentas/:id')
})

test('pantallaDe deja igual las pantallas sin parámetros', () => {
  assert.equal(pantallaDe('/'), '/')
  assert.equal(pantallaDe('/cuentas'), '/cuentas')
  assert.equal(pantallaDe('/movimientos'), '/movimientos')
})

test('pantallaDe no confunde la pantalla de deudas con el detalle de una cuenta', () => {
  assert.equal(pantallaDe('/cuentas/deudas'), '/cuentas/deudas')
  assert.equal(pantallaDe('/cuentas/deudas/'), '/cuentas/deudas')
})

test('pantallaDe ignora la barra final', () => {
  assert.equal(pantallaDe('/cuentas/'), '/cuentas')
})

test('una pantalla aparece animada solo la primera vez que se visita', () => {
  const visitas = crearRegistroDeVisitas()
  assert.equal(visitas.esPrimera('/movimientos'), true)
  visitas.marcar('/movimientos')
  assert.equal(visitas.esPrimera('/movimientos'), false)
  assert.equal(visitas.esPrimera('/cuentas'), true)
})
