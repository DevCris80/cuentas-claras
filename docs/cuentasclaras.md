# Cuentas Claras — Documento de Arquitectura

**Tipo:** Sistema de finanzas personales (uso individual)
**Para:** Cristian Villamil
**Estado:** Fases 1, 1.5, 1.6 y 2 completas; Fase 3 descartada; Fase 4 (capa de IA) en curso: primer entregable, el bot de Telegram. Vocabulario en `CONTEXT.md` y decisiones en `docs/adr/`
**Última actualización:** 2026-12-23

> Visión, arquitectura de alto nivel y roadmap por fases del proyecto. Para el vocabulario canónico ver `CONTEXT.md`, para decisiones vigentes `docs/adr/` y para reglas operativas del repo `CLAUDE.md`.

---

## 1. Resumen y objetivo

Cuentas Claras es una aplicación de finanzas personales de un solo usuario, pensada para llevar el control completo del dinero: lo que entra, lo que sale, lo que se debe y lo que se está construyendo como patrimonio, con categorización asistida por IA como diferencial frente a una hoja de cálculo.

El proyecto tiene doble función: ser la herramienta que Cristian usa para ordenar sus propias finanzas, y ser un proyecto de portafolio que demuestra diseño de API, modelado de datos financieros e integración de agentes de IA.

---

## 2. Alcance funcional

Cuatro módulos funcionales cubren el ciclo financiero completo, más un módulo transversal de IA que potencia a los otros cuatro.

### 2.1 Movimientos (core)
Registro de ingresos y gastos, categorización, cuentas múltiples (Lulo Bank, efectivo) con saldo inicial, transferencias entre cuentas propias (ej. retiro de cajero), búsqueda y filtros por período o categoría.

### 2.2 Bolsillos y metas (core)
Bolsillos recargables con ciclos flexibles por categoría (y cuentas configurables), que también cubren un límite mensual fijo, metas de ahorro con fecha objetivo, y alertas informativas al acercarse o superar un cupo.

### 2.3 Deudas y créditos (core)
Tarjetas de crédito, préstamos y cuotas; fechas de pago, tasas, saldo pendiente y proyección de cuándo quedan saldadas.

### 2.4 Inversiones y patrimonio (core)
Registro de activos e inversiones, evolución del patrimonio neto (activos − deudas) mes a mes.

### 2.5 Módulo transversal — asistente con IA
- **Registro desde Telegram**: un mensaje en español o inglés ("almuerzo 18 mil en efectivo") se convierte en una propuesta de `Movimiento` que el usuario confirma, corrige o cancela con botones.
- **Categorización automática**: al registrar un movimiento, un modelo sugiere la categoría a partir de la descripción, aprendiendo de las correcciones manuales.
- **Insights periódicos**: resumen conversacional del mes ("gastaste 18% más en restaurantes que el mes pasado") en vez de solo gráficas.
- **Asistente de consulta**: preguntas en lenguaje natural sobre las propias finanzas ("¿cuánto le debo aún a la tarjeta?", "¿voy bien con la meta de ahorro?").

---

## 3. Fuentes de datos e ingreso

El dinero entra por tres canales distintos, así que el sistema necesita más de un método de ingreso conviviendo en la misma app.

| Fuente | Naturaleza | Método de ingreso |
|---|---|---|
| Lulo Bank | Cuenta digital, movimientos electrónicos | Registro manual, idealmente rápido (pocos taps, categoría sugerida por IA en la Fase 4) — sin Open Banking público en Colombia hoy, así que la conexión directa a la API del banco no es viable a corto plazo. |
| Efectivo | Gastos e ingresos en mano | Registro manual, idealmente rápido (pocos taps, categoría sugerida por IA en la Fase 4), o con un mensaje al bot de Telegram. |
| Aportes de los padres | Ingresos periódicos u ocasionales | Registro manual como ingreso, con su propia categoría/etiqueta para diferenciarlo de ingresos propios. |

**Implicación de diseño:** el modelo de datos necesita una entidad `Cuenta` con un `tipo_origen` (digital, efectivo) — en vez de asumir un único flujo de datos "bancario". Los aportes de los padres no son un tipo de `Cuenta` propio: son una `Categoría` de ingreso sobre una `Cuenta` existente (ver `CONTEXT.md`).

---

## 4. Requerimientos no funcionales

- **Privacidad primero**: son datos financieros personales; ningún dato sale del sistema salvo las llamadas explícitas al modelo de IA para categorización/insights, y esas llamadas deben poder desactivarse.
- **Un usuario hoy, extensible mañana**: el modelo de datos incluye `usuario_id` desde el inicio aunque la autenticación pueda simplificarse al principio, así migrar a multiusuario (por ejemplo, compartir con pareja o familia) no exige rehacer el esquema.
- **Bajo volumen, sin presión de escala**: cientos de movimientos al mes, no miles por segundo. La prioridad es la calidad del modelo de datos y la experiencia de registro rápido, no el rendimiento a gran escala.
- **Disponible desde el celular**: el registro de gastos en efectivo ocurre en el momento, así que la interfaz debe ser cómoda de usar desde el navegador móvil.

---

## 5. Arquitectura propuesta

Una API REST en FastAPI concentra la lógica de negocio y expone endpoints consumidos por un frontend web instalable (PWA). La IA se modela como un servicio interno separado, para poder evolucionarlo o incluso extraerlo sin tocar el núcleo de movimientos.

```mermaid
flowchart TB
    Client["Cliente web (PWA)\nregistro · reportes · chat IA"]
    API["API — FastAPI\nREST · verifica JWT de Supabase Auth · reglas de negocio"]
    DB[("Postgres (Supabase)\nmovimientos · cuentas · deudas")]
    Auth["Supabase Auth\nlogin · JWT"]
    Telegram["Telegram\nchat privado con el bot"]
    AI["API de Gemini\nextrae la propuesta del mensaje"]

    Client --> API
    Client -->|"login · refresco de sesión"| Auth
    API --> DB
    API -->|"verifica JWT"| Auth
    Telegram -->|"webhook con secreto"| API
    API -->|"respuestas y botones"| Telegram
    API -->|"si IA_HABILITADA"| AI
```

El bot vive en la misma API (`api/src/cuentas_claras_api/telegram/`), no en un servicio aparte. El modelo solo lee el primer mensaje y propone; validar, completar, corregir y guardar es código determinista que usa las mismas reglas que la app. El proveedor queda detrás de la interfaz `ExtractorDeMovimiento`, y Telegram detrás de `ClienteTelegram`.

FastAPI es la única capa de API — no se expone la API autogenerada de Supabase (PostgREST) ni se usa Row Level Security como mecanismo de autorización (ver `docs/adr/0002-supabase-postgres-y-auth-gestionados.md`).

Capas de soporte:
- **Base de datos** — `SQLAlchemy` 2.0, sobre Postgres de Supabase (stack local en desarrollo, gestionado en producción)
- **Auth** — Supabase Auth (login + JWT); el frontend inicia sesión directo con `supabase-js` y FastAPI verifica el JWT
- **IA** — Gemini Flash como primer proveedor, intercambiable; se evalúa con un dataset propio de 110 mensajes (`api/evals/`)

---

## 6. Modelo de datos preliminar

Entidades principales, a nivel de borrador — suficiente para arrancar el diseño de la base de datos sin cerrar aún los detalles de cada campo.

| Entidad | Descripción | Relaciones clave |
|---|---|---|
| `Usuario` | Titular de las finanzas (hoy uno solo) | 1–N con todo lo demás |
| `Cuenta` | Origen del dinero con saldo propio: Lulo Bank, efectivo. Tiene un saldo inicial con fecha de corte | N Movimientos por cuenta; origen o destino de N Transferencias |
| `Movimiento` | Ingreso o gasto individual: monto (COP), fecha, descripción | Pertenece a Cuenta y Categoría |
| `Transferencia` | Traslado de dinero entre dos Cuentas propias; sin Categoría, no es ingreso ni gasto | Cuenta origen y Cuenta destino |
| `Categoría` | Etiqueta de clasificación (comida, transporte, aporte de los padres...), CRUD del usuario | N Movimientos, N Bolsillos |
| `Bolsillo` | Cupo recargable con ciclos flexibles por categoría y cuentas configurables | Referencia una Categoría, N Cuentas opcionales, N recargas vinculadas a Movimientos |
| `Meta de ahorro` | Objetivo de ahorro con monto y fecha objetivo | Independiente de categoría de gasto |
| `Deuda` | Especialización de Cuenta — tarjeta de crédito, préstamo bancario o préstamo personal: saldo, tasa, cuota | Movimientos de gasto (compras, intereses, cuota de manejo) contra la Deuda; pagos y desembolsos como Transferencias |
| `Inversión` | Activo o inversión: tipo, valor actual, histórico | N Valorizaciones en el tiempo |

---

## 7. Stack tecnológico

Basado en FastAPI, con las piezas mínimas para no sobre-construir en esta primera fase.

| Capa | Elección | Por qué |
|---|---|---|
| API | `FastAPI` + `Pydantic` | Stack elegido; tipado y documentación OpenAPI automática |
| ORM / datos | `SQLAlchemy` 2.0 + `Alembic` | Migraciones versionadas desde el día uno; Alembic es el único dueño de las tablas de negocio |
| Base de datos | `PostgreSQL` de `Supabase`: stack local (`supabase start`) en desarrollo y tests, proyecto gestionado en producción | Tipos de dato financieros (`DECIMAL`) y soporte real de fechas/consultas agregadas; mismo motor y mismo Auth en dev y prod, sin depender del free tier (que pausa por inactividad) para desarrollar |
| Auth | `Supabase Auth` (JWT): login desde el frontend con `supabase-js`, verificado en FastAPI | Cumple "contraseña + JWT desde el inicio" sin construir login a mano para un solo usuario |
| IA | `Gemini` Flash por HTTP, tras la interfaz `ExtractorDeMovimiento`; el modelo exacto va en `GEMINI_MODEL` | Tiene nivel gratuito y salida con esquema JSON. Cambiar de proveedor es escribir otro adaptador |
| Frontend | PWA ligera con `React` + `TypeScript` (`Vite`), tipos del cliente generados desde el OpenAPI | Estado cliente ágil para registro rápido desde el celular (autocompletado de categoría, validación instantánea). Instalable, pero sin modo offline por ahora |
| Empaquetado | `Docker` para la API | Supabase cubre base de datos y auth gestionados; no se monta un Postgres propio en docker-compose |

---

## 8. Roadmap por fases

### Fase 1 — Núcleo de movimientos
Modelo de datos base, API CRUD de cuentas/movimientos/categorías, transferencias entre cuentas, registro manual desde el frontend, reportes simples por período. Corre en local.

### Fase 1.5 — Despliegue
Despliegue accesible desde cualquier lugar (nube con capa gratuita), para empezar a usar la app con datos reales desde el celular. Adelantado desde la Fase 5: el valor de la herramienta está en registrar el gasto en el momento. API en Cloud Run, frontend en Cloudflare Pages, Supabase gestionado, despliegue automático desde `main` e instalación como PWA (ver `docs/adr/0005-despliegue-cloud-run-y-cloudflare-pages.md`).

### Fase 1.6 — Identidad visual
Que la app tenga imagen propia antes de sumarle pantallas: sistema de diseño (paleta pizarra y malva en claro y oscuro, estilo "Softly"), campo de monto con separador de miles, navegación móvil y de escritorio, pantalla de inicio, color e ícono por categoría y cuenta, y pulido. Ver `docs/diseno.md` y `docs/adr/0006-identidad-visual-softly.md`.

### Fase 2 — Metas, bolsillos y deudas
En este orden: metas de ahorro con `Abono`s virtuales, bolsillos recargables con ciclos que cierra el usuario y gasto vinculado a un bolsillo, y deudas (tarjeta de crédito, préstamo bancario, préstamo personal) con pagos como `Transferencia`, recordatorio de cuota de manejo en la fecha de corte, "a pagar en este corte" y una calculadora de meses e intereses con tasa E.A. Las alertas son solo dentro de la app, sin push. Ver `CONTEXT.md`, `docs/adr/0001-deuda-especializacion-de-cuenta.md`, `docs/adr/0007-bolsillo-separado-de-presupuesto-y-cuenta.md` y `docs/adr/0008-presupuesto-se-retira-bolsillo-lo-cubre.md` (los límites mensuales por categoría se retiraron: los cubre `Bolsillo`).

### Fase 3 — Importación de extractos (descartada)
Se descartó por innecesaria: el registro de movimientos es manual y rápido, tanto en Lulo Bank como en efectivo. Se conserva el número para no desalinear las referencias a las Fases 4, 5 y 6 ni los ADRs históricos.

### Fase 4 — Capa de IA
**Primer entregable: bot de Telegram** para registrar ingresos y gastos en lenguaje natural (español e inglés), con confirmación humana y correcciones deterministas, y evaluaciones de la extracción segmentadas por idioma. La primera versión cubre solo cuentas digitales y de efectivo; `Deuda`, `Transferencia` y `Bolsillo` se registran en la app.

**Después:** categorización automática con aprendizaje de correcciones, resumen mensual conversacional, asistente de consultas en lenguaje natural.

### Fase 5 — Patrimonio
Inversiones y cálculo de patrimonio neto en el tiempo.

### Fase 6 — Landing page
Página pública de presentación de la app, con el estilo de `docs/diseno.md`. Se hace al final: por ahora solo importa poder usar la app.

---

## 9. Seguridad y privacidad

- Autenticación con contraseña + JWT desde el inicio vía Supabase Auth, aunque sea de un solo usuario — evita dejarlo "para después" y nunca hacerlo.
- Variables sensibles (claves de API de IA, credenciales de base de datos) fuera del código, en variables de entorno.
- Las llamadas al servicio de IA se desactivan por completo con `IA_HABILITADA=false`, que es el valor por defecto. Encendidas, solo salen el texto del mensaje, la fecha y los nombres de las `Cuenta`s de dinero y `Categoría`s: ni saldos, ni historial, ni identificadores.
- El webhook de Telegram exige un secreto, solo atiende chats privados vinculados a un usuario y limita por chat las llamadas al modelo.
- Backups periódicos de la base de datos. **Pendiente:** no se hacen en la Fase 1.5 (riesgo aceptado, ver ADR-0005).

---

## 10. Decisiones pendientes

- **Proveedor de IA para insights y asistente**: Gemini Flash cubre la extracción del bot; falta decidir si sirve para el resto de la Fase 4 y su costo esperado.
- **Backups de la base de datos**: no se hacen por ahora (riesgo aceptado, ver ADR-0005). Revisar cuando haya meses de historial cargado.
- **Dinero que el usuario presta** (alguien le debe): fuera de la Fase 2.
- **Notificaciones push** para alertas: por ahora solo dentro de la app.
- **Modo offline**: registrar sin conexión y sincronizar después. Se decide tras usar la app unas semanas.

Resuelto vía grilling — ver `CONTEXT.md` y `docs/adr/`: modelo de Deuda como especialización de Cuenta, Supabase para Postgres y Auth, React como frontend, y Transferencia como concepto separado de Movimiento.
