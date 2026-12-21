import assert from 'node:assert/strict'
import { test } from 'node:test'

import {
  accionesDeDeuda,
  accionInicialDeDeuda,
  cuerpoDeDeuda,
  errorDePago,
  esCuentaDeDinero,
  proyectarDeuda,
  saldoParaCampo,
  type AccionDeDeuda,
  type ValoresDeDeuda,
} from './deudas.ts'

test('solo las cuentas digitales y de efectivo son cuentas de dinero', () => {
  assert.equal(esCuentaDeDinero({ tipo: 'digital' }), true)
  assert.equal(esCuentaDeDinero({ tipo: 'efectivo' }), true)
  assert.equal(esCuentaDeDinero({ tipo: 'deuda' }), false)
})

test('la tarjeta de crédito admite abono y gasto; los préstamos solo abono', () => {
  assert.deepEqual(accionesDeDeuda('tarjeta_de_credito'), ['abono', 'gasto'])
  assert.deepEqual(accionesDeDeuda('prestamo_bancario'), ['abono'])
  assert.deepEqual(accionesDeDeuda('prestamo_personal'), ['abono'])
})

test('los préstamos siempre empiezan en abono, con o sin acción preferida', () => {
  const preferidas: Array<AccionDeDeuda | undefined> = [undefined, 'abono', 'gasto']
  for (const preferida of preferidas) {
    assert.equal(accionInicialDeDeuda('prestamo_bancario', preferida), 'abono')
    assert.equal(accionInicialDeDeuda('prestamo_personal', preferida), 'abono')
  }
})

test('la tarjeta de crédito no preselecciona acción si no hay preferida', () => {
  assert.equal(accionInicialDeDeuda('tarjeta_de_credito', undefined), '')
  assert.equal(accionInicialDeDeuda('tarjeta_de_credito'), '')
})

test('la tarjeta de crédito respeta la acción preferida', () => {
  assert.equal(accionInicialDeDeuda('tarjeta_de_credito', 'abono'), 'abono')
  assert.equal(accionInicialDeDeuda('tarjeta_de_credito', 'gasto'), 'gasto')
})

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

const DEUDA = { tipo: 'deuda', saldo: '-200000.00', fecha_saldo_inicial: '2026-01-01' } as const
const pago = (monto: string, fecha = '2026-03-01') => ({ monto, fecha })

test('no se puede pagar más de lo que se debe', () => {
  assert.equal(errorDePago(DEUDA, pago('500000.00')), 'Solo debes $ 200.000')
  assert.equal(errorDePago(DEUDA, pago('200000.01')), 'Solo debes $ 200.000')
  assert.equal(errorDePago(DEUDA, pago('200000.00')), null)
  assert.equal(
    errorDePago({ ...DEUDA, saldo: '-200000.50' }, pago('200000.51')),
    'Solo debes $ 200.000,50',
  )
})

test('una deuda al día no recibe pagos', () => {
  for (const saldo of ['0.00', '5000.00']) {
    assert.equal(errorDePago({ ...DEUDA, saldo }, pago('1.00')), 'Esta deuda ya está al día')
  }
})

test('un pago anterior al saldo inicial no tiene tope', () => {
  assert.equal(errorDePago(DEUDA, pago('500000.00', '2025-12-31')), null)
  assert.equal(errorDePago(DEUDA, pago('500000.00', '2026-01-01')), 'Solo debes $ 200.000')
})

test('al editar un pago cuenta de vuelta lo que ya había pagado', () => {
  const anterior = { efecto: '50000.00', fecha: '2026-02-01' }
  assert.equal(errorDePago(DEUDA, pago('250000.00'), anterior), null)
  assert.equal(errorDePago(DEUDA, pago('250000.01'), anterior), 'Solo debes $ 250.000')
})

test('un pago anterior al saldo inicial no devuelve nada al editarlo', () => {
  const anterior = { efecto: '50000.00', fecha: '2025-12-01' }
  assert.equal(errorDePago(DEUDA, pago('200000.01'), anterior), 'Solo debes $ 200.000')
})

test('lo editado que antes era un cargo se descuenta', () => {
  const anterior = { efecto: '-50000.00', fecha: '2026-02-01' }
  assert.equal(errorDePago(DEUDA, pago('150000.00'), anterior), null)
  assert.equal(errorDePago(DEUDA, pago('150000.01'), anterior), 'Solo debes $ 150.000')
})

test('en una deuda pagada de más se puede editar sin agrandar el exceso', () => {
  const pasada = { ...DEUDA, saldo: '100000.00' }
  const anterior = { efecto: '300000.00', fecha: '2026-02-01' }
  assert.equal(errorDePago(pasada, pago('300000.00'), anterior), null)
  assert.equal(errorDePago(pasada, pago('250000.00'), anterior), null)
  assert.equal(errorDePago(pasada, pago('300000.01'), anterior), 'Solo debes $ 200.000')
})

test('una cuenta que no es deuda no tiene tope', () => {
  assert.equal(errorDePago({ ...DEUDA, tipo: 'efectivo' }, pago('500000.00')), null)
})

test('saldoParaCampo escribe lo que se debe de una deuda', () => {
  assert.equal(saldoParaCampo(DEUDA), '200.000')
  assert.equal(saldoParaCampo(DEUDA, { efecto: '50000.00', fecha: '2026-02-01' }), '250.000')
  // Un cargo que se convierte en pago deja de deberse: es el mismo tope de `errorDePago`.
  assert.equal(saldoParaCampo(DEUDA, { efecto: '-50000.00', fecha: '2026-02-01' }), '150.000')
  assert.equal(saldoParaCampo({ ...DEUDA, saldo: '0.00' }), null)
})

test('saldoParaCampo escribe el saldo de una cuenta, si hay', () => {
  const cuenta = { ...DEUDA, tipo: 'digital' }
  assert.equal(saldoParaCampo({ ...cuenta, saldo: '80000.50' }), '80.000,50')
  assert.equal(saldoParaCampo({ ...cuenta, saldo: '-5000.00' }), null)
  assert.equal(saldoParaCampo({ ...cuenta, saldo: '0.00' }), null)
})
