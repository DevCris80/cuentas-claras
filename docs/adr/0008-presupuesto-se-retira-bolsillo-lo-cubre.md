---
status: accepted
---

# Se retira Presupuesto: Bolsillo cubre el mismo control

`Presupuesto` (límite mensual fijo por `Categoría`) y `Bolsillo` (cupo recargable con `Ciclo`s que cierra el `Usuario`) son, vistos en abstracto, lo mismo: una cantidad de plata para gastar en una `Categoría`, con avisos al 80 % y al 100 %. Tener los dos obligaba a elegir entre dos modelos casi iguales y duplicaba avisos en Inicio y al registrar. Nos quedamos con `Bolsillo`, que es el más general: un límite mensual fijo es un `Bolsillo` que se recarga y se cierra cada mes.

## Consequences

- La API ya no expone `/presupuestos`; la migración `0015_sin_presupuestos` borra sus tablas (no estaban en producción).
- Planear queda con Bolsillos y Metas; Inicio solo avisa de Bolsillos y Deudas.
- Reemplaza lo que ADR-0007 dice de `Presupuesto`; el resto de ADR-0007 sigue vigente.
