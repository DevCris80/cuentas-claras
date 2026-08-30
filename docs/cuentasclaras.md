# Cuentas Claras — Documento de Arquitectura

**Tipo:** Sistema de finanzas personales (uso individual)
**Para:** Cristian Villamil
**Estado:** v0.2 — decisiones de Fase 1 cerradas vía grilling, ver `CONTEXT.md` y `docs/adr/`
**Última actualización:** 2026-08-30

> Este documento es la fuente de verdad del proyecto. Está pensado para pasarse como contexto a Claude Code (por ejemplo, como `CLAUDE.md` o referencia inicial) y guiar la implementación fase por fase. Actualízalo a medida que se tomen decisiones nuevas.

---

## 1. Resumen y objetivo

Cuentas Claras es una aplicación de finanzas personales de un solo usuario, pensada para llevar el control completo del dinero: lo que entra, lo que sale, lo que se debe y lo que se está construyendo como patrimonio, con categorización asistida por IA como diferencial frente a una hoja de cálculo.

El proyecto tiene doble función: ser la herramienta que Cristian usa para ordenar sus propias finanzas, y ser un proyecto de portafolio que demuestra diseño de API, modelado de datos financieros e integración de agentes de IA.

---

## 2. Alcance funcional

Cuatro módulos funcionales cubren el ciclo financiero completo, más un módulo transversal de IA que potencia a los otros cuatro.

### 2.1 Movimientos (core)
Registro de ingresos y gastos, categorización, cuentas múltiples (Lulo Bank, efectivo, aportes de padres), búsqueda y filtros por período o categoría.

### 2.2 Presupuesto y metas (core)
Límites de gasto por categoría, metas de ahorro con fecha objetivo, alertas al acercarse o superar un límite mensual.

### 2.3 Deudas y créditos (core)
Tarjetas de crédito, préstamos y cuotas; fechas de pago, tasas, saldo pendiente y proyección de cuándo quedan saldadas.

### 2.4 Inversiones y patrimonio (core)
Registro de activos e inversiones, evolución del patrimonio neto (activos − deudas) mes a mes.

### 2.5 Módulo transversal — asistente con IA
- **Categorización automática**: al importar o registrar un movimiento, un modelo sugiere la categoría a partir de la descripción, aprendiendo de las correcciones manuales.
- **Insights periódicos**: resumen conversacional del mes ("gastaste 18% más en restaurantes que el mes pasado") en vez de solo gráficas.
- **Asistente de consulta**: preguntas en lenguaje natural sobre las propias finanzas ("¿cuánto le debo aún a la tarjeta?", "¿voy bien con la meta de ahorro?").

---

## 3. Fuentes de datos e ingreso

El dinero entra por tres canales distintos, así que el sistema necesita más de un método de ingreso conviviendo en la misma app.

| Fuente | Naturaleza | Método de ingreso |
|---|---|---|
| Lulo Bank | Cuenta digital, movimientos electrónicos | Importación de extracto (Excel/PDF) — sin Open Banking público en Colombia hoy, así que la conexión directa a la API del banco no es viable a corto plazo. |
| Efectivo | Gastos e ingresos en mano | Registro manual, idealmente rápido (pocos taps, categoría sugerida por IA). |
| Aportes de los padres | Ingresos periódicos u ocasionales | Registro manual como ingreso, con su propia categoría/etiqueta para diferenciarlo de ingresos propios. |

**Implicación de diseño:** el modelo de datos necesita una entidad `Cuenta` con un `tipo_origen` (digital, efectivo) y un módulo de importación capaz de parsear CSV/Excel y, más adelante, PDF con OCR — en vez de asumir un único flujo de datos "bancario". Los aportes de los padres no son un tipo de `Cuenta` propio: son una `Categoría` de ingreso sobre una `Cuenta` existente (ver `CONTEXT.md`).

---

## 4. Requerimientos no funcionales

- **Privacidad primero**: son datos financieros personales; ningún dato sale del sistema salvo las llamadas explícitas al modelo de IA para categorización/insights, y esas llamadas deben poder desactivarse.
- **Un usuario hoy, extensible mañana**: el modelo de datos incluye `usuario_id` desde el inicio aunque la autenticación pueda simplificarse al principio, así migrar a multiusuario (por ejemplo, compartir con pareja o familia) no exige rehacer el esquema.
- **Bajo volumen, sin presión de escala**: cientos de movimientos al mes, no miles por segundo. La prioridad es la calidad del modelo de datos y la experiencia de registro rápido, no el rendimiento a gran escala.
- **Disponible desde el celular**: el registro de gastos en efectivo ocurre en el momento, así que la interfaz debe ser cómoda de usar desde el navegador móvil.

---

## 5. Arquitectura propuesta

Una API REST en FastAPI concentra la lógica de negocio y expone endpoints consumidos por un frontend web instalable (PWA). La importación de extractos y la IA se modelan como servicios internos separados, para poder evolucionarlos o incluso extraerlos sin tocar el núcleo de movimientos.

```mermaid
flowchart TB
    Client["Cliente web (PWA)\nregistro · reportes · chat IA"]
    API["API — FastAPI\nREST · verifica JWT de Supabase Auth · reglas de negocio"]
    DB[("Postgres (Supabase)\nmovimientos · cuentas · deudas")]
    Auth["Supabase Auth\nlogin · JWT"]
    Import["Servicio de importación\nCSV · Excel · PDF (OCR)"]
    AI["Servicio de IA\ncategorización · insights\nasistente conversacional"]

    Client --> API
    API --> DB
    API --> Auth
    API --> Import
    API --> AI
```

FastAPI es la única capa de API — no se expone la API autogenerada de Supabase (PostgREST) ni se usa Row Level Security como mecanismo de autorización (ver `docs/adr/0002-supabase-postgres-y-auth-gestionados.md`).

Capas de soporte:
- **Base de datos** — `SQLAlchemy` / `SQLModel`, sobre Postgres gestionado por Supabase
- **Auth** — Supabase Auth (login + JWT), verificado en FastAPI
- **Importación** — `pandas` / `openpyxl`
- **IA** — API de LLM (agente propio)

---

## 6. Modelo de datos preliminar

Entidades principales, a nivel de borrador — suficiente para arrancar el diseño de la base de datos sin cerrar aún los detalles de cada campo.

| Entidad | Descripción | Relaciones clave |
|---|---|---|
| `Usuario` | Titular de las finanzas (hoy uno solo) | 1–N con todo lo demás |
| `Cuenta` | Origen del dinero con saldo propio: Lulo Bank, efectivo | N Movimientos por cuenta |
| `Movimiento` | Ingreso o gasto individual: monto (COP), fecha, descripción | Pertenece a Cuenta y Categoría |
| `Categoría` | Etiqueta de clasificación (comida, transporte, aporte de los padres...), CRUD del usuario | N Movimientos, N Presupuestos |
| `Presupuesto` | Límite mensual por categoría o meta de ahorro | Referencia una Categoría |
| `Deuda` | Especialización de Cuenta — tarjeta de crédito o préstamo: saldo, tasa, cuota | Movimientos de compra y de pago contra la misma Deuda |
| `Inversión` | Activo o inversión: tipo, valor actual, histórico | N Valorizaciones en el tiempo |
| `ImportaciónExtracto` | Registro de cada carga de extracto y su resultado | Genera N Movimientos |

---

## 7. Stack tecnológico

Basado en FastAPI, con las piezas mínimas para no sobre-construir en esta primera fase.

| Capa | Elección | Por qué |
|---|---|---|
| API | `FastAPI` + `Pydantic` | Stack elegido; tipado y documentación OpenAPI automática |
| ORM / datos | `SQLModel` o `SQLAlchemy` + `Alembic` | Migraciones versionadas desde el día uno |
| Base de datos | `PostgreSQL` gestionado por `Supabase`, desde el día uno (dev y prod) | Tipos de dato financieros (`DECIMAL`) y soporte real de fechas/consultas agregadas, sin divergencia dev/prod ni infraestructura propia que mantener |
| Auth | `Supabase Auth` (JWT), verificado en FastAPI | Cumple "contraseña + JWT desde el inicio" sin construir login a mano para un solo usuario |
| Importación | `pandas` + `openpyxl` | Lectura de extractos CSV/Excel de Lulo Bank |
| IA | API de LLM (Claude/OpenAI) vía agente propio | Categorización, insights y el asistente conversacional |
| Frontend | PWA ligera con `React` | Estado cliente ágil para registro rápido desde el celular (autocompletado de categoría, validación instantánea) |
| Empaquetado | `Docker` para servicios propios (API, importación) | Supabase cubre base de datos y auth gestionados; no se monta un Postgres propio en docker-compose |

---

## 8. Roadmap por fases

### Fase 1 — Núcleo de movimientos
Modelo de datos base, API CRUD de cuentas/movimientos/categorías, registro manual desde el frontend, reportes simples por período.

### Fase 2 — Presupuesto, metas y deudas
Límites por categoría, metas de ahorro con seguimiento, módulo de tarjetas/préstamos con proyección de pago.

### Fase 3 — Importación de extractos
Carga de archivos de Lulo Bank (CSV/Excel), parseo y conciliación contra movimientos ya registrados manualmente.

### Fase 4 — Capa de IA
Categorización automática con aprendizaje de correcciones, resumen mensual conversacional, asistente de consultas en lenguaje natural.

### Fase 5 — Patrimonio y despliegue
Inversiones, cálculo de patrimonio neto en el tiempo, y despliegue accesible desde cualquier lugar (nube con capa gratuita).

---

## 9. Seguridad y privacidad

- Autenticación con contraseña + JWT desde el inicio vía Supabase Auth, aunque sea de un solo usuario — evita dejarlo "para después" y nunca hacerlo.
- Variables sensibles (claves de API de IA, credenciales de base de datos) fuera del código, en variables de entorno.
- Los extractos bancarios cargados se procesan y se descartan (o se cifran en reposo) — no quedan archivos originales sueltos en el servidor.
- Las llamadas al servicio de IA deben poder desactivarse por completo si en algún momento no se quiere que ningún movimiento salga del sistema.
- Backups periódicos de la base de datos, incluso si el despliegue inicial es local.

---

## 10. Decisiones pendientes

- **Proveedor de IA**: qué modelo/API usar para el agente de categorización e insights, y su costo esperado con el volumen real de movimientos. (Fase 4, no bloquea Fase 1.)
- **Dónde correr la API y el servicio de importación en producción**: Supabase ya resuelve base de datos y auth (capa gratuita); falta decidir el hosting del propio FastAPI (ver riesgo de pausa por inactividad en `docs/adr/0002-supabase-postgres-y-auth-gestionados.md`).

Resuelto vía grilling — ver `CONTEXT.md` y `docs/adr/`: modelo de Deuda como especialización de Cuenta, Supabase para Postgres y Auth, y React como frontend.
