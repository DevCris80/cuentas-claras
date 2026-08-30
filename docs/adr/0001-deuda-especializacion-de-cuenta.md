# Deuda es una especialización de Cuenta, no una entidad separada

Una compra con tarjeta de crédito genera un `Movimiento` directamente contra la `Deuda` correspondiente, en vez de modelar `Deuda` como una entidad aislada que solo registra pagos mensuales. Decidimos así porque una compra con tarjeta es simultáneamente un gasto y un aumento del saldo pendiente — tratarlas por separado habría obligado a un doble registro del mismo evento económico (el gasto en una `Cuenta` y el pago en la `Deuda`).

## Consecuencias

`Deuda` hereda los campos de `Cuenta` (saldo) y añade tasa, cuota y fecha de pago. El `Movimiento` de compra y el `Movimiento` de pago mensual son dos tipos de movimiento distintos sobre la misma `Deuda`.
