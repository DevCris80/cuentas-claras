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
Etiqueta de clasificación de un `Movimiento` (comida, transporte, aporte de los padres...). El usuario tiene CRUD completo sobre sus propias categorías desde el inicio — no es una lista fija. Lleva un `Color` y un `Ícono`, que la identifican en listas y en las gráficas de reportes. Todo `Usuario` recibe una sola vez un juego de `Categoría`s predefinidas, que puede editar o eliminar como las demás. La IA sugiere categoría al registrar un movimiento; las correcciones manuales alimentan su aprendizaje.

**Color**:
Tono que lleva una `Categoría`, una `Cuenta`, una `Meta de ahorro` o un `Bolsillo`: uno de la paleta base de doce (pizarra, malva, salvia, terracota, ocre, lavanda, ciruela, musgo, cielo, durazno, petróleo, grafito), guardado por su nombre, o uno propio del `Usuario`, guardado en hex. Cada uno se ve con un tono para el tema claro y otro para el oscuro (`docs/diseno.md`). Lo creado sin elegir color recibe pizarra. No indica ingreso ni gasto: eso lo dicen el signo y los colores semánticos.

**Ícono**:
Dibujo de un conjunto pequeño y fijo que lleva una `Categoría`. La app ofrece unos para gasto (comida, mercado, transporte, hogar, servicios, salud, educación, ocio, ropa, regalos, familia, mascotas, viajes) y otros para ingreso (trabajo, extra, ventas, inversiones, ahorro, regalos, familia); etiqueta sirve para ambos y es el que queda sin elegir. Las `Cuenta`s no llevan ícono.

**Aporte de los padres**:
Una `Categoría` de ingreso, no un tipo de `Cuenta`. El dinero entra a una `Cuenta` real ya existente (efectivo o Lulo Bank) y se etiqueta con esta categoría para diferenciarlo de ingresos propios.

**Bolsillo**:
Cupo de gasto recargable para una `Categoría` de gasto, que no aparta ni bloquea saldo real. Lo consumen los `Movimiento`s de gasto vinculados a él desde el inicio del `Ciclo` actual: cada gasto se vincula a un solo `Bolsillo` como máximo, y al registrarlo se sugiere el `Bolsillo` cuya `Cuenta` sugerida coincide con la del gasto. Las `Transferencia`s no lo tocan. Se recarga a mano o al registrar un `Movimiento` de ingreso. El `Usuario` cierra el `Ciclo` cuando quiere y decide si el sobrante o el faltante pasa al siguiente; los ciclos cerrados quedan como historial. Avisa al 80% consumido y al agotarse, sin bloquear gastos. Una `Categoría` puede tener varios `Bolsillo`s. Es el único control de gasto de la app: un límite mensual fijo es un `Bolsillo` que se recarga y se cierra cada mes (ADR-0008).
_Avoid_: presupuesto, sobre

**Ciclo**:
Período de un `Bolsillo` entre dos cierres hechos por el `Usuario`. No tiene duración fija; las recargas dentro de un ciclo amplían su cupo sin reiniciarlo. Al cerrarlo, el `Usuario` elige si lo disponible (sobrante o faltante) pasa al siguiente; ese arrastre se ajusta solo si después cambia algo del ciclo cerrado.

**Meta de ahorro**:
Plata que el `Usuario` lleva apartada, con monto objetivo opcional: sin él es un ahorro sin meta, que solo lleva la cuenta de lo ahorrado. Con monto puede tener fecha objetivo, y entonces indica cuánto abonar al mes para llegar; sin monto no hay fecha. Al crearla se puede anotar lo que ya estaba ahorrado, que entra como su primer `Abono`. En pantalla se llama «Ahorro». Separada de `Bolsillo`. Lleva un `Color`. Avanza solo con sus `Abono`s: no está ligada a una `Categoría` ni al saldo de una `Cuenta`.

**Abono**:
Registro de dinero que el `Usuario` aparta para una `Meta de ahorro` (monto, fecha, nota). Es virtual: no cambia el saldo de ninguna `Cuenta` ni aparece en reportes de gasto. Un abono negativo es un retiro, cuando se usa lo ahorrado.
_Avoid_: aporte (ya es `Aporte de los padres`), depósito

**Deuda**:
Especialización de `Cuenta`: dinero que el `Usuario` debe. Es de uno de tres tipos: tarjeta de crédito, préstamo bancario o préstamo personal (alguien le prestó). Tasa, cuota y fecha de pago son opcionales; la tarjeta de crédito suma fecha de corte y valor de la cuota de manejo. Un gasto hecho con la `Deuda` (compra con tarjeta, almuerzo que pagó quien prestó) es un `Movimiento` de gasto directamente contra ella, igual que los intereses y la cuota de manejo. Recibir el dinero de un préstamo y pagar la `Deuda` son `Transferencia`s, no ingresos ni gastos. Se muestra como lo que se debe, aparte del dinero disponible.
_Avoid_: crédito, préstamo (usar Deuda como término paraguas), pasivo

**Inversión**:
Activo o inversión: tipo, valor actual, histórico de valorizaciones. Alimenta el cálculo de patrimonio neto (activos − deudas).

**ImportaciónExtracto**:
Registro de cada carga de extracto bancario (CSV/Excel/PDF) y su resultado. Genera N `Movimiento`. El extracto original se procesa y se descarta o cifra — no queda archivo suelto.
