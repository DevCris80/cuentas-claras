# Cuentas Claras — Dominio

App de finanzas personales de un solo usuario, con categorización asistida por IA. Ver `docs/cuentasclaras.md` para arquitectura, stack y roadmap completos.

## Language

**Usuario**:
Titular de las finanzas. Hoy uno solo, pero el modelo incluye `usuario_id` desde el inicio para no rehacer el esquema si se vuelve multiusuario.

**Cuenta**:
Origen o destino real del dinero, con saldo propio: digital (Lulo Bank) o efectivo. `Deuda` es una especialización de `Cuenta`.
_Avoid_: cliente, account holder

**Movimiento**:
Ingreso o gasto individual (monto, fecha, descripción) que pertenece a una `Cuenta` y a una `Categoría`. El monto se expresa únicamente en COP — no hay soporte multi-moneda por ahora.
_Avoid_: transacción

**Categoría**:
Etiqueta de clasificación de un `Movimiento` (comida, transporte, aporte de los padres...). El usuario tiene CRUD completo sobre sus propias categorías desde el inicio — no es una lista fija. La IA sugiere categoría al registrar un movimiento; las correcciones manuales alimentan su aprendizaje.

**Aporte de los padres**:
Una `Categoría` de ingreso, no un tipo de `Cuenta`. El dinero entra a una `Cuenta` real ya existente (efectivo o Lulo Bank) y se etiqueta con esta categoría para diferenciarlo de ingresos propios.

**Presupuesto**:
Límite de gasto mensual por `Categoría`, o meta de ahorro con fecha objetivo. Dispara alertas al acercarse o superar el límite.

**Deuda**:
Especialización de `Cuenta` — tarjeta de crédito o préstamo, con saldo, tasa, cuota y fecha de pago. Una compra con tarjeta genera un `Movimiento` directamente contra la `Deuda`, porque es simultáneamente un gasto y un aumento del saldo pendiente; no hay doble registro contra otra cuenta.
_Avoid_: crédito, préstamo (usar Deuda como término paraguas)

**Inversión**:
Activo o inversión: tipo, valor actual, histórico de valorizaciones. Alimenta el cálculo de patrimonio neto (activos − deudas).

**ImportaciónExtracto**:
Registro de cada carga de extracto bancario (CSV/Excel/PDF) y su resultado. Genera N `Movimiento`. El extracto original se procesa y se descarta o cifra — no queda archivo suelto.
