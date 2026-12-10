---
status: accepted
---

# Identidad visual "Softly" con paleta pizarra y malva

La app adopta un estilo calmado y táctil ("Softly": píldoras, radios grandes, sombras suaves, grano sutil, movimiento lento, tipografía Outfit) con la paleta pizarra azulada y malva elegida por el usuario, en tema claro y oscuro. Decidimos así porque la app ya se usa a diario desde el celular y un diseño genérico de CRUD no la hace agradable de abrir; elegir la identidad antes de la Fase 2 evita rehacer las pantallas de presupuestos y deudas. Los detalles (colores, reglas de montos, navegación, animaciones) están en `docs/diseno.md`, que es la fuente de verdad.

## Considered Options

- La paleta del diseño original "Softly" (crema, salvia, coral) — descartada: el usuario prefirió la paleta fría, más sobria.
- Diseño genérico sin identidad propia — descartado: es lo que había y es lo que se quiere dejar.
- Hacer primero la landing — descartado: por ahora solo importa poder usar la app; la landing pasa a la Fase 6.

## Consequences

- Los colores viven solo como variables de tema en `web/src/index.css`; el código no lleva hex sueltos.
- Hacen falta colores semánticos (ingreso/gasto) que la paleta base no trae, y una paleta base de 12 colores para categorías y cuentas, a la que el usuario puede sumar colores propios.
- `Categoría` gana `color` e `ícono`, y `Cuenta` gana `color`: cambia el esquema, la API y `CONTEXT.md`.
- Todo monto que se escribe usa `CampoMonto` (punto de miles, coma decimal); `type="number"` queda prohibido para montos.
- Las fuentes se instalan con la app (`@fontsource`); no se piden a Google Fonts.
