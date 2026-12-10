import assert from 'node:assert/strict'
import { test } from 'node:test'

import { cuerpoDeDeuda, type ValoresDeDeuda } from './deudas.ts'

const TARJETA: ValoresDeDeuda = {
  nombre: 'Visa',
  tipo_deuda: 'tarjeta_de_credito',
  saldo_inicial: '500.000',
  fecha_saldo_inicial: '2026-01-01',
  color: 'pizarra',
  tasa_ea: '24,5',
  cuota: '150.000',
  dia_de_pago: '15',
  dia_de_corte: '20',
  cuota_de_manejo: '12.000',
}

test('el saldo adeudado se envía negativo y la tasa como fracción', () => {
  const cuerpo = cuerpoDeDeuda(TARJETA)

  assert.equal(cuerpo.saldo_inicial, '-500000.00')
  assert.equal(cuerpo.tasa_ea, '0.245000')
})

test('los montos y días opcionales se envían como texto y número', () => {
  const cuerpo = cuerpoDeDeuda(TARJETA)

  assert.equal(cuerpo.cuota, '150000.00')
  assert.equal(cuerpo.dia_de_pago, 15)
  assert.equal(cuerpo.dia_de_corte, 20)
  assert.equal(cuerpo.cuota_de_manejo, '12000.00')
})

test('un préstamo no envía los campos exclusivos de la tarjeta', () => {
  const cuerpo = cuerpoDeDeuda({ ...TARJETA, tipo_deuda: 'prestamo_personal' })

  assert.equal(cuerpo.dia_de_corte, null)
  assert.equal(cuerpo.cuota_de_manejo, null)
})

test('los campos opcionales vacíos se envían en nulo', () => {
  const cuerpo = cuerpoDeDeuda({
    ...TARJETA,
    tasa_ea: '',
    cuota: '',
    dia_de_pago: '',
    dia_de_corte: '',
    cuota_de_manejo: '',
  })

  assert.equal(cuerpo.tasa_ea, null)
  assert.equal(cuerpo.cuota, null)
  assert.equal(cuerpo.dia_de_pago, null)
})
