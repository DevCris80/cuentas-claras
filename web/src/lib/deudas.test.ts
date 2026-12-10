import assert from 'node:assert/strict'
import { test } from 'node:test'

import { cuerpoDeDeuda, proyectarDeuda, type ValoresDeDeuda } from './deudas.ts'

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

// E.A. que equivale a un 1 % mensual: 1,01^12 − 1.
const UNO_MENSUAL = 0.12682503013196977

test('simula mes a mes con la tasa mensual equivalente a la E.A.', () => {
  // 1000 → 10 de interés, quedan 510 → 5,10, quedan 15,10 → 0,151 y se termina.
  const proyeccion = proyectarDeuda(1000, 500, UNO_MENSUAL)
  assert.ok(typeof proyeccion === 'object')
  assert.equal(proyeccion?.meses, 3)
  assert.equal(proyeccion?.intereses?.toFixed(3), '15.251')
})

test('un pago que no supera el interés del primer mes nunca termina', () => {
  assert.equal(proyectarDeuda(1000, 9, UNO_MENSUAL), null)
  assert.equal(proyectarDeuda(1000, 10, UNO_MENSUAL), null)
})

test('sin tasa solo da los meses, redondeados hacia arriba', () => {
  assert.deepEqual(proyectarDeuda(300000, 90000, null), { meses: 4, intereses: null })
  assert.deepEqual(proyectarDeuda(300000, 100000, null), { meses: 3, intereses: null })
})

test('con tasa cero no hay intereses', () => {
  assert.deepEqual(proyectarDeuda(300000, 90000, 0), { meses: 4, intereses: 0 })
})

test('un pago apenas por encima del interés no cuelga la pantalla', () => {
  assert.equal(proyectarDeuda(1_000_000, 10_000.000001, UNO_MENSUAL), 'mas_de_un_siglo')
})
