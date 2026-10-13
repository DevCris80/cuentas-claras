---
status: accepted
---

# Transferencia es un concepto propio, no un par de Movimientos

Mover dinero entre dos `Cuenta`s del mismo `Usuario` (ej. retiro de cajero: Lulo Bank → efectivo) se registra como una `Transferencia` — un solo registro con cuenta origen y cuenta destino, sin `Categoría` — en vez de un `Movimiento` de gasto en una cuenta más un `Movimiento` de ingreso en la otra. Decidimos así porque el par gasto + ingreso infla los totales de ingresos y gastos del período aunque no se ganó ni se gastó nada, y porque dos registros sueltos pueden desincronizarse al editar o borrar uno solo.

## Considered Options

- Dos `Movimiento`s con una `Categoría` especial excluida de los reportes — descartado: cada reporte tendría que acordarse de excluirla, y nada ata los dos registros entre sí.
- Un tercer valor `transferencia` en `Movimiento.tipo` — descartado: `Movimiento` dejaría de pertenecer siempre a una `Categoría` y a una sola `Cuenta`, rompiendo su definición en `CONTEXT.md`.

## Consequences

El saldo de una `Cuenta` es `Saldo inicial` + ingresos − gastos + `Transferencia`s recibidas − `Transferencia`s enviadas. La vista de una `Cuenta` mezcla `Movimiento`s y `Transferencia`s por fecha para que el saldo se pueda explicar renglón a renglón; los reportes y el filtro por `Categoría` solo ven `Movimiento`s.

En Fase 2, pagar la tarjeta desde Lulo Bank es este mismo caso (Lulo Bank → `Deuda`). El ADR-0001 habla de un "`Movimiento` de pago mensual" sobre la `Deuda`; habrá que revisarlo entonces, porque ese pago encaja mejor como `Transferencia`.
