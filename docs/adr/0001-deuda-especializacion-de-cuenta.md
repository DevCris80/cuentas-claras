# Deuda es una especialización de Cuenta, no una entidad separada

Una compra con tarjeta de crédito genera un `Movimiento` directamente contra la `Deuda` correspondiente, en vez de modelar `Deuda` como una entidad aislada que solo registra pagos mensuales. Decidimos así porque una compra con tarjeta es simultáneamente un gasto y un aumento del saldo pendiente — tratarlas por separado habría obligado a un doble registro del mismo evento económico (el gasto en una `Cuenta` y el pago en la `Deuda`).

## Consecuencias

`Deuda` hereda los campos de `Cuenta` (saldo) y añade tasa, cuota y fecha de pago. Las compras, los intereses y la cuota de manejo son `Movimiento`s de gasto contra la `Deuda`. **Corregido en la Fase 2:** el pago de la `Deuda` no es un `Movimiento` sino una `Transferencia` desde la `Cuenta` con la que se paga (y el desembolso de un préstamo, una `Transferencia` desde la `Deuda`). Si el pago fuera un `Movimiento`, la compra se contaría dos veces como gasto en los reportes.
