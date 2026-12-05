# Diseño — Cuentas Claras

Identidad visual de la app. Los colores y las reglas de aquí son la fuente de verdad: el código los toma de las variables de tema de `web/src/index.css` y **nunca lleva un hex suelto**. La única excepción son los archivos estáticos que no pueden leer variables CSS (`index.html`, `manifest.webmanifest` y los SVG), que repiten valores de esta paleta. Decisión y alternativas en `docs/adr/0006-identidad-visual-softly.md`.

## Dirección

Estilo "Softly": calmado, táctil y sobrio, como una sala de estar digital. Píldoras, radios grandes (2 a 4 rem en contenedores), sombras suaves (`0 4px 20px -2px rgba(0,0,0,0.05)`), grano sutil y movimiento lento. Se usa en móvil y en PC.

- **Tipografía**: Outfit para todo (títulos con tracking `-0.025em`, solo minúsculas tipo oración). Reenie Beanie solo para acentos pequeños, como mensajes de estados vacíos. Ambas instaladas con `@fontsource`, sin pedidos a Google Fonts.
- **Grano**: capa fija sobre toda la app, estática, `feTurbulence` (baseFrequency 0.65), `mix-blend-mode: overlay`, opacidad 0.10–0.15 (no el 0.35 del diseño original: ensucia los números), `pointer-events: none`.
- **Movimiento**: aparición suave (`translateY` 30px → 0, opacidad 0 → 1, 0.8 s) solo en la primera carga de cada pantalla, nunca fila por fila en listas largas. Manchas de fondo difuminadas flotando (6 s, ±10px) solo en la pantalla de inicio. Todo se desactiva con `prefers-reduced-motion`.
- **Fuera de alcance por ahora**: landing page (testimonios, lista de espera, preguntas frecuentes). Es la Fase 6 del roadmap.

## Paleta base

Tomada de la paleta elegida por el usuario: `#191D23`, `#57707A`, `#7E919F`, `#979DAB`, `#C5BAC4`, `#DEDCDC`.

| Rol | Claro | Oscuro |
|---|---|---|
| Fondo | `#EEEDED` | `#14171C` |
| Tarjeta | `#FFFFFF` | `#191D23` |
| Tarjeta elevada | `#DEDCDC` | `#232A32` |
| Texto | `#191D23` | `#DEDCDC` |
| Texto secundario | `#4A626B` | `#979DAB` |
| Acento (relleno de botones) | `#57707A` | `#57707A` |
| Acento (texto, íconos, enlaces) | `#4A626B` | `#7E919F` |
| Acento suave | `#7E919F` | `#7E919F` |
| Resalte (píldoras, selección) | `#C5BAC4` | `#C5BAC4` |
| Borde | `#979DAB` al 30% | `#7E919F` al 20% |

`#57707A` sobre `#EEEDED` da 4,49:1, por debajo de 4,5: por eso el texto usa un tono más oscuro y `#57707A` queda para rellenos. En oscuro, `#57707A` sobre el fondo no alcanza para texto; el texto usa `#7E919F` (5,5:1).

## Colores semánticos

La paleta base no tiene verde ni rojo, y la app los necesita para ingreso, gasto y alertas de presupuesto (Fase 2).

| Rol | Claro | Oscuro |
|---|---|---|
| Ingreso (verde salvia) | `#38714F` | `#8DC2A0` |
| Gasto (rosa terracota) | `#A4504A` | `#E0948C` |

Regla: el color **nunca es el único indicador**; siempre va con signo (`+`/`−`) o flecha. Contraste mínimo 4,5:1 para texto en ambos temas; se valida al implementar.

## Color e ícono de Categorías y Cuentas

- Cada `Categoría` tiene un **color** y un **ícono**; cada `Cuenta` tiene un **color**.
- El color se elige de una **paleta fija de 12 tonos** armonizados con la paleta base (no un selector libre), para que siempre se lea en claro y en oscuro. Las gráficas de Reportes usan esos mismos colores.
- La API guarda el nombre del color; el tono vive en `--paleta-<nombre>` de `web/src/index.css`. En claro el tono es oscuro y en oscuro es claro: todos pasan 4,5:1 sobre el fondo y la tarjeta de su tema (y 3,9:1 o más sobre la tarjeta elevada, suficiente para íconos).

| Nombre | Claro | Oscuro |
|---|---|---|
| pizarra | `#4A626B` | `#8FA3B0` |
| malva | `#7A5C77` | `#C9B3C6` |
| salvia | `#4B7258` | `#9CC4A8` |
| terracota | `#9C5145` | `#E39F91` |
| ocre | `#80642A` | `#D6B773` |
| lavanda | `#5D5C94` | `#ADACDD` |
| ciruela | `#7D4460` | `#D9A0BD` |
| musgo | `#5F6A2C` | `#B9C27C` |
| cielo | `#386A8A` | `#93C1DE` |
| durazno | `#995A33` | `#E8AD87` |
| petroleo | `#2D6B6B` | `#88C5C1` |
| grafito | `#5A606B` | `#AAB0BB` |

- El ícono se elige de un conjunto pequeño de `lucide` (16: etiqueta, comida, mercado, transporte, hogar, servicios, salud, educación, ocio, ropa, regalos, trabajo, ahorro, familia, mascotas, viajes). El nombre que guarda la API se traduce a su dibujo en `web/src/lib/paleta.ts`.
- El ícono va sobre una píldora del color al 16 %; el color de la `Cuenta`, como un punto junto a su nombre. Siempre al lado del nombre: el color nunca es lo único que identifica.
- Lo que ya existía recibe un color por defecto: la migración los reparte en orden de creación para que las gráficas no salgan de un solo tono. Lo nuevo propone el primer color que nadie usa.

## Números y montos

- Siempre con formato colombiano: **punto para miles, coma para decimales** (`$ 1.500.000`, `$ 80.000,50`). Vale al mostrar y al escribir.
- Los montos se escriben con el componente `CampoMonto` (campo de texto con teclado numérico, nunca `type="number"`):
  - Pone el punto de miles mientras se escribe.
  - Solo la coma separa decimales (hasta 2); un punto tecleado se ignora.
  - Acepta pegar `1500000` o `1.500.000`; una pegada con más de una coma (`1,500,000`) se lee como formato inglés.
  - Al editar, carga el monto con formato.
  - Envía a la API el texto decimal (`"80000.50"`).

## Tema

Claro y oscuro. Sigue el del dispositivo, con un interruptor manual en ajustes.

## Navegación

- **Móvil**: barra flotante en forma de píldora abajo (alcance del pulgar), con un botón central "+" para registrar un movimiento en un drawer de Vaul. Lleva las secciones principales (Inicio, Movimientos, Cuentas); las demás (Reportes, Transferir, Categorías) van en «Más»: el inicio ya muestra lo gastado e ingresado en el mes. La sección activa se marca con una píldora detrás del ícono y texto en negrita, no solo con color.
- **PC (pantallas anchas)**: barra lateral fija a la izquierda, mismos íconos y paleta, con "Registrar movimiento" arriba; el contenido va centrado a ~1100px. "Registrar movimiento" abre un `Dialog`. Pantalla ancha es desde el corte `lg` de Tailwind (64rem).
- **Inicio** (`/`, la entrada de la app): manda el saldo total de las `Cuenta`s, grande y sin tarjeta; debajo, el mes en curso con lo gastado más grande que lo ingresado; al lado en PC (debajo en móvil), los últimos 5 `Movimiento`s. Es la única pantalla con manchas de fondo.

## Logo e imágenes

- Los logos e íconos de la app se hacen en **SVG** (a mano, vectoriales), incluidos favicon e íconos de la PWA.
- Las imágenes que de verdad lo necesiten se generan con Gemini desde el cliente `agy` (`gemini-3.8-flash`).

## Librerías de UI

Para evitar el aspecto genérico de componentes hechos a mano y cuidar accesibilidad y micro-interacciones:

- **Foundation**: `shadcn/ui` (sobre Radix UI) estilizado con los tokens de este documento (radios grandes, píldoras, sombras suaves, sin usar estilos por defecto genéricos).
- **Specialists**:
  - **Sonner** para toasts de confirmación y error (reemplaza avisos inline).
  - **Vaul** para drawers táctiles en móvil (ej. botón `+` de registrar movimiento y filtros). En PC los flujos equivalentes usan `Dialog` de `shadcn/ui`.
  - **NumberFlow** para animar cambios en saldos y totales, desactivado si `prefers-reduced-motion` está activo.
- **Sin librerías flashy**: no se instalan librerías de efectos pesados (Aceternity, Magic UI); la atmósfera visual viene del grano sutil y las manchas suaves en inicio.

## Restricciones anti-slop

Reglas negativas obligatorias al diseñar o construir pantallas:

- **Sin grids uniformes de tarjetas**: nunca poner 4 tarjetas KPI idénticas en fila; variar jerarquía visual, pesos tipográficos y contenedores según la importancia del dato.
- **Sin copy de relleno**: prohibidos saludos genéricos (*"¡Buenos días!"*), subtítulos vacíos o badges/pills decorativos sin dato real.
- **Sin controles ad-hoc**: botones, inputs, selects, modales y menús salen de `shadcn/ui` / `Vaul` / `Sonner`, nunca `div`s clickeables ni clases sueltas improvisadas.
- **Sin depender solo del color**: todo estado o signo financiero lleva indicador textual, signo (`+`/`−`) o ícono además del color.
- **Sin gradientes ni glows genéricos**: mantener la paleta pizarra y malva plana y sobria.
