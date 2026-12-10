---
status: accepted (la parte de Presupuesto la reemplaza ADR-0008)
---

# Bolsillo es un concepto propio, separado de Presupuesto y de Cuenta

El control de dinero dedicado a una `Categoría` con ciclos irregulares y recargables (por ejemplo, dinero para comida que llega en fechas variables y puede ampliarse con aportes propios) se modela como un `Bolsillo` — un cupo virtual recargable por `Categoría` y `Cuenta`(s) configurables, con ciclos flexibles, historial de ciclos y arrastre opcional de sobrantes — sin apartar ni bloquear el saldo real de las `Cuenta`s y sin reemplazar a `Presupuesto` (límite mensual fijo) ni a `Meta de ahorro`.

Decidimos así porque el `Presupuesto` mensual por calendario no se adapta a ingresos en fechas variables ni a recargas acumulables, y partir el saldo real de las `Cuenta`s en sobres obligaría a repartir cada ingreso manualmente y complicaría la conciliación de `Renglón`es contra el banco.

## Considered Options

- **Sobrecargar `Presupuesto`** haciéndolo a veces mensual fijo y a veces recargable con rollover — descartado: mezcla dos modelos mentales distintos bajo un mismo nombre y vuelve ambiguo qué ocurre al cambiar de mes o al vincular un ingreso.
- **Sobres que apartan saldo real de `Cuenta`s** (estilo YNAB) — descartado: obliga a distribuir cada ingreso antes de usarlo, complica registrar un gasto si el sobre no tiene saldo, y rompe la simplicidad de `Cuenta` como dinero real único.
- **`Cuenta` virtual por categoría** — descartado: `Cuenta` representa dinero real (Lulo Bank, efectivo); convertir un cupo en `Cuenta` haría que cada gasto requiera una `Transferencia` o doble registro.

## Consequences

- `Bolsillo`, `Presupuesto` y `Meta de ahorro` conviven como conceptos separados en `CONTEXT.md`, todos dentro de la Fase 2.
- El consumo de un `Bolsillo` es la suma de los `Movimiento`s de gasto **vinculados a él** desde el inicio del ciclo actual; nunca bloquea el registro de un gasto real y solo emite alertas preventivas e informativas.
- **Corregido en la Fase 2: cada gasto se vincula a un Bolsillo, no se filtra por Cuenta.** Al registrar un gasto de una `Categoría` con `Bolsillo`(s), el formulario ofrece "Descontar de: [Bolsillo]". Viene preseleccionado el `Bolsillo` cuya `Cuenta` coincide con la del gasto y, si ninguna coincide, viene en "ninguno". Cada gasto descuenta de un solo `Bolsillo` como máximo, y el vínculo se puede cambiar al editarlo. Las `Transferencia`s nunca tocan un `Bolsillo`.
  - *Descartado: consumo automático por `Categoría`*: cuenta gastos pagados con otra plata.
  - *Descartado: filtro rígido por `Cuenta`*: deja de ver los gastos cuando la plata del `Bolsillo` se mueve de `Cuenta` (efectivo consignado en Lulo Bank, retiro de cajero).
  - *Descartado: marcar el `Bolsillo` a mano en cada gasto, sin preselección*: agrega un paso a cada registro desde el celular.
- Al registrar un `Movimiento` de ingreso se puede elegir opcionalmente recargar un `Bolsillo`: editar o borrar ese ingreso actualiza o revierte la recarga (con aviso al usuario), mientras que borrar el `Bolsillo` conserva intactos todos los `Movimiento`s reales de las `Cuenta`s.
