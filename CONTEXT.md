# Cuentas Claras — Dominio

App de finanzas personales de un solo usuario, con categorización asistida por IA. Ver `docs/cuentasclaras.md` para arquitectura, stack y roadmap completos.

## Language

**Usuario**:
Titular de las finanzas. Hoy uno solo, pero el modelo incluye `usuario_id` desde el inicio para no rehacer el esquema si se vuelve multiusuario.

**Cuenta**:
Origen o destino real del dinero, con saldo propio: digital (Lulo Bank) o efectivo. Su saldo parte de un `Saldo inicial` y cambia con sus `Movimiento`s y `Transferencia`s. Lleva un `Color` para reconocerla en listas y selectores. `Deuda` es una especialización de `Cuenta`.
_Avoid_: cliente, account holder

**Saldo inicial**:
Dinero que una `Cuenta` tenía en una fecha de corte dada. Es un atributo de la `Cuenta`, no un `Movimiento` — no cuenta como ingreso en ningún reporte. Solo los `Movimiento`s y `Transferencia`s desde esa fecha cambian el saldo; los anteriores son historial que alimenta reportes pero ya están reflejados en el `Saldo inicial`.

**Movimiento**:
Ingreso o gasto individual (monto, fecha, descripción) que pertenece a una `Cuenta` y a una `Categoría`. El monto se expresa únicamente en COP — no hay soporte multi-moneda por ahora. Mover dinero entre `Cuenta`s propias no es un `Movimiento` — es una `Transferencia`.
_Avoid_: transacción

**Transferencia**:
Traslado de dinero entre dos `Cuenta`s del mismo `Usuario` (ej. retiro de cajero: Lulo Bank → efectivo). No lleva `Categoría` y no es ingreso ni gasto: cambia el saldo de ambas `Cuenta`s sin afectar los totales de ningún reporte.
_Avoid_: retiro, traspaso, movimiento entre cuentas

**Renglón**:
Una línea del detalle de una `Cuenta`: un `Movimiento` suyo o una `Transferencia` en la que participa, con el monto visto desde esa `Cuenta` (positivo si entra, negativo si sale). El `Saldo inicial` más los renglones desde la fecha de corte da el saldo.
_Avoid_: extracto (es el archivo del banco, ver `ImportaciónExtracto`), línea, asiento

**Categoría**:
Etiqueta de clasificación de un `Movimiento` (comida, transporte, aporte de los padres...). El usuario tiene CRUD completo sobre sus propias categorías desde el inicio — no es una lista fija. Lleva un `Color` y un `Ícono`, que la identifican en listas y en las gráficas de reportes. La IA sugiere categoría al registrar un movimiento; las correcciones manuales alimentan su aprendizaje.

**Color**:
Tono de la paleta fija de doce (pizarra, malva, salvia, terracota, ocre, lavanda, ciruela, musgo, cielo, durazno, petróleo, grafito) que lleva una `Categoría` o una `Cuenta`. Se guarda el nombre, no el tono: cada nombre tiene un tono para el tema claro y otro para el oscuro (`docs/diseno.md`). No es un selector libre. Lo creado sin elegir color recibe pizarra. No indica ingreso ni gasto: eso lo dicen el signo y los colores semánticos.
_Avoid_: hex, tono libre

**Ícono**:
Dibujo de un conjunto pequeño y fijo (etiqueta, comida, mercado, transporte, hogar, servicios, salud, educación, ocio, ropa, regalos, trabajo, ahorro, familia, mascotas, viajes) que lleva una `Categoría`. Sin elegir, es etiqueta. Las `Cuenta`s no llevan ícono.

**Aporte de los padres**:
Una `Categoría` de ingreso, no un tipo de `Cuenta`. El dinero entra a una `Cuenta` real ya existente (efectivo o Lulo Bank) y se etiqueta con esta categoría para diferenciarlo de ingresos propios.

**Presupuesto**:
Límite de gasto mensual fijo por `Categoría`. Dispara alertas al acercarse o superar el límite, sin bloquear el registro de `Movimiento`s reales.

**Bolsillo**:
Cupo de gasto recargable con ciclos flexibles para una `Categoría` (opcionalmente filtrado a una o varias `Cuenta`s específicas), sin apartar ni bloquear el saldo real de las `Cuenta`s. Su consumo se calcula sobre los `Movimiento`s de gasto de esa `Categoría` desde el inicio del ciclo actual; puede recargarse manualmente o vincularse a un `Movimiento` de ingreso, conserva historial de ciclos cerrados con opción de arrastrar sobrantes, y emite alertas preventivas e informativas sin bloquear gastos.

**Meta de ahorro**:
Objetivo de ahorro con monto y fecha objetivo, separado de `Presupuesto` y `Bolsillo`.

**Deuda**:
Especialización de `Cuenta` — tarjeta de crédito o préstamo, con saldo, tasa, cuota y fecha de pago. Una compra con tarjeta genera un `Movimiento` directamente contra la `Deuda`, porque es simultáneamente un gasto y un aumento del saldo pendiente; no hay doble registro contra otra cuenta.
_Avoid_: crédito, préstamo (usar Deuda como término paraguas)

**Inversión**:
Activo o inversión: tipo, valor actual, histórico de valorizaciones. Alimenta el cálculo de patrimonio neto (activos − deudas).

**ImportaciónExtracto**:
Registro de cada carga de extracto bancario (CSV/Excel/PDF) y su resultado. Genera N `Movimiento`. El extracto original se procesa y se descarta o cifra — no queda archivo suelto.
