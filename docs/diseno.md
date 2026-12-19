# Diseño — Cuentas Claras

Identidad visual de la app. Los colores y las reglas de aquí son la fuente de verdad: el código los toma de las variables de tema de `web/src/index.css` y **nunca lleva un hex suelto**. La única excepción son los archivos estáticos que no pueden leer variables CSS (`index.html`, `manifest.webmanifest` y los SVG), que repiten valores de esta paleta. Decisión y alternativas en `docs/adr/0006-identidad-visual-softly.md`.

## Dirección

Estilo "Softly": calmado, táctil y sobrio, como una sala de estar digital. Píldoras, esquinas redondeadas sin exagerar (1,25 a 1,5 rem en contenedores: más tapa el contenido de las filas), sombras suaves (`0 4px 20px -2px rgba(0,0,0,0.05)`), grano sutil y movimiento lento. Se usa en móvil y en PC.

- **Tipografía**: Outfit para todo (títulos con tracking `-0.025em`, solo minúsculas tipo oración). Instalada con `@fontsource`, sin pedidos a Google Fonts.
- **Grano**: capa fija sobre toda la app, estática, `feTurbulence` (baseFrequency 0.65), `mix-blend-mode: overlay`, opacidad 0.10–0.15 (no el 0.35 del diseño original: ensucia los números), `pointer-events: none`.
- **Movimiento**: aparición suave (sube 30px con `top`, no con `transform`, que movería las manchas `fixed` del inicio; opacidad 0 → 1, 0.8 s) de la pantalla entera, solo la primera vez que se abre cada pantalla en la sesión (volver a ella no la repite; el detalle de cualquier cuenta cuenta como una sola pantalla: `lib/aparicion.ts` y `componentes/Aparicion.tsx`). Nunca fila por fila en listas largas. Manchas de fondo difuminadas flotando (6 s, ±10px) solo en la pantalla de inicio. Saldos y totales cambian con `NumberFlow` (`MontoAnimado`). Todo se desactiva con `prefers-reduced-motion`: la regla global de `index.css` y `NumberFlow` por sí solo.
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

La paleta base no tiene verde ni rojo, y la app los necesita para ingreso, gasto y alertas de bolsillos (Fase 2).

| Rol | Claro | Oscuro |
|---|---|---|
| Ingreso (verde salvia) | `#38714F` | `#8DC2A0` |
| Gasto (rosa terracota) | `#A4504A` | `#E0948C` |
| Aviso (ocre, bolsillo cerca de agotarse) | `#80642A` | `#D6B773` |

Regla: el color **nunca es el único indicador**; siempre va con signo (`+`/`−`) o flecha. Contraste mínimo 4,5:1 para texto en ambos temas; se valida al implementar.

## Color e ícono

- Cada `Categoría` tiene un **color** y un **ícono**; cada `Cuenta`, `Meta de ahorro` y `Bolsillo` tiene un **color**.
- El color se elige de una **paleta base de 12 tonos** o se crea uno propio con «+»; al propio se le ajusta la luminosidad según el tema (`tonoDe`) para que se lea en claro y en oscuro. En pantalla se ve solo el color, sin su nombre. Las gráficas de Reportes usan esos mismos colores.
- La API guarda el nombre del color de la paleta, o el hex (`#a1b2c3`) si es propio. El tono de cada nombre vive en `--paleta-<nombre>` de `web/src/index.css`. En claro el tono es oscuro y en oscuro es claro: todos pasan 4,5:1 sobre el fondo y la tarjeta de su tema (y 3,9:1 o más sobre la tarjeta elevada, suficiente para íconos).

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

- El ícono se elige de un conjunto pequeño de `lucide`, distinto para gasto y para ingreso, en un desplegable con el nombre al lado. El nombre que guarda la API se traduce a su dibujo en `web/src/lib/paleta.ts`.
- El ícono va sobre una píldora del color al 16 % (`IconoDeCategoria` en listas, `IconoSuelto` más pequeño dentro de opciones); el color de la `Cuenta`, como un punto junto a su nombre (`NombreDeCuenta`, que baja de línea si el nombre es largo). Siempre al lado del nombre: el color nunca es lo único que identifica.
- En el selector de ícono, el elegido se ve como quedará: con el color elegido, sobre su píldora al 16 % y con un aro del mismo tono.
- Lo que ya existía recibe un color por defecto: la migración los reparte en orden de creación para que las gráficas no salgan de un solo tono. Lo nuevo propone el primer color que nadie usa.

## Números y montos

- Siempre con formato colombiano: **punto para miles, coma para decimales** (`$ 1.500.000`, `$ 80.000,50`). Vale al mostrar y al escribir.
- Los montos se escriben con el componente `CampoMonto` (campo de texto, nunca `type="number"`; en PC pide teclado numérico y en táctil usa la «Digitadora»):
  - Pone el punto de miles mientras se escribe.
  - Solo la coma separa decimales (hasta 2); un punto tecleado se ignora.
  - Acepta pegar `1500000` o `1.500.000`; una pegada con más de una coma (`1,500,000`) se lee como formato inglés.
  - Al editar, carga el monto con formato.
  - Envía a la API el texto decimal (`"80000.50"`).
  - Acepta operaciones `+ − × ÷` (`12.000+3.500`), con × y ÷ antes que + y −. El resultado se calcula exacto y se redondea a centavos; al salir del campo, pulsar «Listo» o guardar queda solo el resultado. Una operación sin terminar (`5.000 +`) vale `5.000`. Un resultado negativo solo se acepta donde el monto puede serlo.

### Digitadora

En pantallas táctiles (puntero principal: el dedo) los montos se escriben con el teclado propio de la app (`Digitadora`), no con el del sistema; en PC se sigue escribiendo con el teclado físico.

- Teclas: dígitos, coma decimal, borrar y `÷ × − +`. El resultado va en grande, con la operación debajo.
- **Registrar un movimiento o en una deuda** ocupa toda la pantalla: cerrar arriba a la izquierda, monto grande, datos en medio, digitadora fija abajo y el botón de guardar. Al escribir la descripción la digitadora se esconde para dejar sitio al teclado del sistema. La tarjeta de registro de Movimientos solo aparece en PC: en táctil se registra desde el «+».
- **Sin selección por defecto**: «Gasto / Ingreso» (y «Abono / Gasto» en una tarjeta de crédito, al entrar por el «+») arrancan sin elegir; las categorías aparecen al elegir el tipo y enviar sin elegirlo muestra una alerta junto al selector.
- **Los demás formularios** abren la digitadora abajo al tocar el monto, con «Listo».
- **Borrar** quita lo último; mantenerlo oprimido borra toda la operación.
- **«Saldo actual»** es un botón bajo la descripción en movimientos y transferencias (no una tecla): escribe el saldo de la cuenta (en una transferencia, la de origen) o, si es un pago a una Deuda, lo que se debe.

## Tema

Claro y oscuro. Sigue el del dispositivo, con un interruptor manual en ajustes.

## Navegación

- **Registrar**: el «+» móvil, el botón «Registrar» de la barra lateral en PC y los botones de registrar del Inicio abren un mini-menú (`DropdownMenu`) con «Movimiento» y «Deuda». Los dos paneles van a pantalla completa con Digitadora en táctil. En «Movimiento» solo aparecen cuentas de dinero. En «Deuda», el abono es una transferencia desde una cuenta de dinero hacia la deuda, y el gasto aplica solo a tarjetas de crédito (los préstamos solo admiten abonos). Los botones «Registrar pago» abren «Deuda → Abono» con esa deuda ya elegida, sin cambiar de pantalla.
- **Cuentas**: se alterna entre «Cuentas» (dinero) y «Deudas» con la misma navegación de píldora que Planear.
- **Móvil**: barra flotante en forma de píldora abajo (alcance del pulgar), con un botón central "+" que abre el mini-menú de registro. Lleva las secciones principales (Inicio, Movimientos, Cuentas); las demás (Reportes, Planear, Transferir, Categorías) van en «Más»: el inicio ya muestra lo gastado e ingresado en el mes. La sección activa se marca con una píldora detrás del ícono y texto en negrita, no solo con color.
- **PC (pantallas anchas)**: barra lateral fija a la izquierda, mismos íconos y paleta, con «Registrar» arriba; el contenido va centrado a ~1100px. Sus opciones abren un `Dialog`. Pantalla ancha es desde el corte `lg` de Tailwind (64rem).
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

## Patrones de pantalla

Lo que comparten las pantallas, para que las de la Fase 2 sigan igual:

- **Flujos encima de la pantalla**: registrar, editar, filtrar, crear una cuenta y confirmar una eliminación se abren en `PanelAdaptable`: drawer de Vaul en móvil y `Dialog` en PC, con el mismo contenido (registrar un movimiento, a pantalla completa en táctil: ver «Digitadora»). Toma el foco al abrir y lo devuelve al botón que lo abrió (si ya no está, al `<main>`, como cuando se elimina una fila: `lib/foco.ts`). Mientras guarda o elimina (`ocupado`) no se cierra. Nada se edita dentro de la fila de una lista.
- **Eliminar** siempre pregunta antes (`ConfirmarEliminacion`), con lo que se va a borrar y "No se puede deshacer".
- **Avisos**: confirmaciones y errores de guardar van en toasts de Sonner. Solo quedan en la pantalla los errores de un campo (junto al campo, `role="alert"`) y el error al cargar una pantalla (`Alert`).
- **Carga**: esqueletos con la forma de lo que va a llegar (`Cargando`: lista, tarjetas, formulario, inicio, cuenta o reporte), que asoman tras 0,25 s para no parpadear si la API responde rápido. Nunca un "Cargando…" suelto.
- **Vacíos**: `EstadoVacio`, con el mensaje en Outfit y, cuando hay algo que hacer, el botón para hacerlo (crear la primera cuenta, limpiar los filtros...).
- **Listas**: una tarjeta con filas separadas por un borde; cada fila lleva el ícono o el punto de color, el nombre y el monto con signo. Las acciones van como botones `ghost` pequeños; en las filas de `Movimiento` (`MovimientoEnLista`), que en el celular necesitan todo el ancho para sus detalles, van en un menú «⋯». Un selector cerrado muestra su valor en una sola línea, cortado si no cabe.

## Restricciones anti-slop

Reglas negativas obligatorias al diseñar o construir pantallas:

- **Sin grids uniformes de tarjetas**: nunca poner 4 tarjetas KPI idénticas en fila; variar jerarquía visual, pesos tipográficos y contenedores según la importancia del dato.
- **Sin copy de relleno**: prohibidos saludos genéricos (*"¡Buenos días!"*), subtítulos vacíos o badges/pills decorativos sin dato real.
- **Sin controles ad-hoc**: botones, inputs, selects, modales y menús salen de `shadcn/ui` / `Vaul` / `Sonner`, nunca `div`s clickeables ni clases sueltas improvisadas. Única excepción: las barras del color propio (`ColorPropio`, dos `<input type="range">`), porque `shadcn/ui` no trae un selector de color y el del sistema cambia mucho entre celulares.
- **Sin depender solo del color**: todo estado o signo financiero lleva indicador textual, signo (`+`/`−`) o ícono además del color.
- **Sin gradientes ni glows genéricos**: mantener la paleta pizarra y malva plana y sobria.
