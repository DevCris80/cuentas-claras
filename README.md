# Cuentas Claras

Aplicación de finanzas personales en producción (**FastAPI**, **PostgreSQL/Supabase**, **React + TypeScript**) con un **bot de Telegram impulsado por IA** que registra gastos e ingresos desde lenguaje natural (`es-CO` y `en`), validados con un flujo 100 % determinista y medidos con una suite bilingüe de **110 evaluaciones (98,2 % de exactitud global)**.

[Arquitectura](#arquitectura) · [Destaques de ingeniería](#destaques-de-ingeniería) · [Bot de Telegram y evals](#bot-de-telegram) · [Arranque local](#primer-arranque) · [Despliegue](#despliegue-automático)

> El diseño del producto está en [`docs/cuentasclaras.md`](docs/cuentasclaras.md), el vocabulario
> del dominio en [`CONTEXT.md`](CONTEXT.md) y las decisiones técnicas en [`docs/adr/`](docs/adr/).

## Resumen técnico

| Capa | Stack y decisiones clave |
|---|---|
| **Backend** | FastAPI (Python 3.14, `uv`), SQLAlchemy 2.0, migraciones aditivas con Alembic, Cloud Run (`us-east4`) |
| **Base de datos y Auth** | PostgreSQL en Supabase (esquema `app`), verificación JWT vía JWKS |
| **Capa de IA** | Gemini Flash con *Structured Outputs* detrás de un `Protocol` intercambiable, desactivable con `IA_HABILITADA` |
| **Evaluaciones (Evals)** | 110 casos bilingües (77 `es-CO` / 33 `en`), runner CLI reproducible, **98,2 %** de exactitud global (p50 `784 ms`) |
| **Frontend** | React + TypeScript (Vite), tipos generados desde OpenAPI, PWA en Cloudflare Pages |
| **CI/CD** | GitHub Actions con Workload Identity Federation (sin llaves de servicio), migración automática y smoke test post-despliegue |

## Arquitectura

```mermaid
flowchart LR
    WEB["App Web PWA - React + TypeScript"] -->|JWT Supabase| API["API FastAPI - Cloud Run"]
    TG["Telegram - Chat privado"] -->|Webhook + Secret Token| API
    API -->|1er turno: Structured Outputs| GEM["Gemini Flash"]
    GEM -->|JSON revalidado con Pydantic| API
    API -->|Idempotencia, rate limit y FOR UPDATE| PG[("PostgreSQL - Supabase esquema app")]
    API -->|Botones inline deterministas| TG
```

## Destaques de ingeniería

- **IA acotada al primer turno:** el modelo solo interpreta el mensaje inicial con salida JSON estructurada (`response_schema`); completar `Cuenta`/`Categoría` faltantes, confirmar y corregir los últimos 10 movimientos corren con botones inline y parsers deterministas en Python, sin llamadas adicionales al LLM.
- **Seguridad del borde y protección de cuota:** verificación en tiempo constante del webhook (`hmac.compare_digest`, *fail-closed*), rechazo de chats no privados, tope de 500 caracteres antes del LLM, códigos de vinculación 1:1 guardados únicamente como hash SHA-256 (10 min de vigencia), `callback_data` opaco (≤ 64 bytes) y rate limit persistido en Postgres (`10/min` y `100/día` para LLM; `5/10 min` para fallos de `/vincular`).
- **Idempotencia y concurrencia sin estado en memoria:** diseñado para Cloud Run (`--min-instances 0`) con procesamiento síncrono, deduplicación por `update_id` y transiciones atómicas con `SELECT ... FOR UPDATE` para evitar duplicados ante reintentos de Telegram o doble clic en **Confirmar**.
- **Contrato tipado y pruebas deterministas:** suite HTTP de la API contra Postgres y Auth reales locales (`api/tests/`), unitarios puros sin stack (`api/tests_unitarios/`), adaptadores externos (Telegram y Gemini) detrás de `Protocol`s para correr CI sin red real, y tipos de `web/` verificados en CI contra el OpenAPI.

## Bot de Telegram

Registra ingresos y gastos escribiendo como se habla, en español o en inglés: «almuerzo 18 mil en
efectivo», «lunch 18k cash». Un modelo de IA lee ese primer mensaje y propone un `Movimiento`; lo
demás (elegir lo que falta, corregir, confirmar) son botones y reglas fijas, sin IA. Nada se guarda
sin pulsar **Confirmar**. También corrige los últimos 10 movimientos que registró. Las `Deuda`s,
`Transferencia`s y `Bolsillo`s se manejan en la app.

Un chat se vincula con un código de un solo uso que vence a los 10 minutos
(`POST /telegram/codigo-vinculacion`, con la sesión del usuario) y se envía al bot como
`/vincular CÓDIGO`. Se desvincula con `/desvincular` o con `DELETE /telegram/vinculo`.

### Evaluaciones

110 mensajes inventados (77 en español de Colombia y 33 en inglés) con la respuesta que se espera de
cada uno: propuestas completas, propuestas a las que les falta un dato que el bot debe preguntar en
vez de adivinar, y mensajes que debe rechazar. Se mide lo que vería el usuario, después de validar la
respuesta del modelo contra sus `Cuenta`s y `Categoría`s. La exactitud global exige acertar tipo,
monto, cuenta, categoría y fecha a la vez.

**Resultados.** Modelo `gemini-3.5-flash-lite`, 2026-12-24.

| Métrica | global | es-CO | en |
|---|---|---|---|
| Casos | 110 | 77 | 33 |
| Exactitud global | 98,2 % | 97,4 % | 100,0 % |
| Exactitud: tipo | 98,7 % | 98,2 % | 100,0 % |
| Exactitud: monto | 98,7 % | 98,2 % | 100,0 % |
| Exactitud: cuenta | 98,7 % | 98,2 % | 100,0 % |
| Exactitud: categoria | 97,4 % | 96,3 % | 100,0 % |
| Exactitud: fecha | 98,7 % | 98,2 % | 100,0 % |
| Exactitud: descripcion | 94,8 % | 98,2 % | 87,0 % |
| Rechazos: precisión | 97,1 % | 95,8 % | 100,0 % |
| Rechazos: recall | 100,0 % | 100,0 % | 100,0 % |
| Rechazos: motivo correcto | 100,0 % | 100,0 % | 100,0 % |
| Salida con esquema válido | 100,0 % | 100,0 % | 100,0 % |
| Latencia p50 | 784 ms | 811 ms | 768 ms |
| Latencia p95 | 2505 ms | 2505 ms | 2582 ms |

Los dos fallos: «recargué la tullave con 20 mil en efectivo» se rechazó como recarga cuando era un
gasto, y en «llegó el sueldo, 3 palos, a lulo bank» no acertó la
`Categoría`. En una muestra previa de 10 mensajes, dos fallaron por errores pasajeros del proveedor;
en ese caso el bot pide reintentar.

Se corre a mano, con las variables de Gemini definidas, y deja el reporte en `api/evals/resultados/`
(no se versiona):

```sh
cd api && uv run python -m evals.correr            # todo; --limite 10 o --idioma en para acotar
```

### Probarlo en local

Usa un bot solo para desarrollo: Telegram admite un webhook por bot.

1. En [@BotFather](https://t.me/BotFather): `/newbot`, y luego `/setjoingroups` → *Disable*.
2. En `api/.env` (no se versiona):

   ```sh
   TELEGRAM_BOT_TOKEN=<token de BotFather>
   TELEGRAM_WEBHOOK_SECRET=<resultado de: openssl rand -hex 32>
   IA_HABILITADA=true
   GEMINI_API_KEY=<clave de Google AI Studio>
   GEMINI_MODEL=gemini-3.5-flash-lite
   ```

3. Arranca todo: `npm run stack`, `npm run migrar` y `npm run dev`.
4. En otra terminal, abre un túnel HTTPS: `cloudflared tunnel --url http://localhost:8000`.
5. Registra el webhook con la URL que imprime el túnel (cambia en cada arranque):

   ```sh
   curl "https://api.telegram.org/bot<TOKEN>/setWebhook" \
     --data-urlencode "url=https://<TUNEL>.trycloudflare.com/telegram/webhook" \
     --data-urlencode "secret_token=<TELEGRAM_WEBHOOK_SECRET>" \
     --data-urlencode 'allowed_updates=["message","callback_query"]'
   curl "https://api.telegram.org/bot<TOKEN>/getWebhookInfo"
   ```

6. Genera el código de vinculación. La sesión se obtiene con el usuario local (`npm run usuario`) y
   la clave pública de `web/.env.local`:

   ```sh
   curl "http://127.0.0.1:54321/auth/v1/token?grant_type=password" \
     -H "apikey: <VITE_SUPABASE_ANON_KEY>" -H "Content-Type: application/json" \
     -d '{"email":"<CORREO>","password":"<CLAVE>"}'
   curl -X POST http://localhost:8000/telegram/codigo-vinculacion \
     -H "Authorization: Bearer <access_token de la respuesta anterior>"
   ```

7. Escríbele al bot `/vincular CÓDIGO` y luego «almuerzo 18 mil en efectivo».
8. Al terminar: `curl "https://api.telegram.org/bot<TOKEN>/deleteWebhook"`.

### Ponerlo en producción

Se hace una vez y a mano; el CI no toca estas variables. Usa otro bot, otro secreto y otra clave.

1. En Google Cloud, restringe la clave de Gemini a la *Generative Language API*.
2. Guarda los tres secretos en Secret Manager y da a la cuenta de servicio de Cloud Run el rol
   *Secret Manager Secret Accessor* sobre ellos. Para cada uno (`telegram-bot-token`,
   `telegram-webhook-secret`, `gemini-api-key`), sin salto de línea al final:

   ```sh
   printf '%s' '<VALOR>' | gcloud secrets create telegram-bot-token --data-file=-
   ```

3. Cárgalos en el servicio:

   ```sh
   gcloud run services update cuentas-claras-api --project <ID_PROYECTO> --region us-east4 \
     --update-secrets TELEGRAM_BOT_TOKEN=telegram-bot-token:latest,TELEGRAM_WEBHOOK_SECRET=telegram-webhook-secret:latest,GEMINI_API_KEY=gemini-api-key:latest \
     --update-env-vars IA_HABILITADA=true,GEMINI_MODEL=gemini-3.5-flash-lite
   ```

4. Registra el webhook como en el paso 5 de la prueba local, con la URL de Cloud Run.

Para apagar la IA sin desplegar: `--update-env-vars IA_HABILITADA=false`. El bot sigue respondiendo,
pero ningún mensaje sale hacia el modelo.

## Estructura

| Carpeta | Qué es |
|---|---|
| `api/` | API en FastAPI (Python 3.14, `uv`), SQLAlchemy 2.0, migraciones Alembic y `evals/` |
| `web/` | Frontend en React + TypeScript (Vite), con tipos generados desde el OpenAPI de la API |
| `supabase/` | Configuración del stack local de Supabase: solo Postgres y Auth |
| `docs/` | Diseño funcional (`cuentasclaras.md`) y ADRs (`docs/adr/`) |
| `scripts/` | Utilidades de desarrollo |

### La API por dentro

`api/src/cuentas_claras_api/` tiene una carpeta por concepto del dominio (`cuentas/`,
`categorias/`, `movimientos/`, `transferencias/`, `metas/`,
`bolsillos/`, `deudas/`, `reportes/`), y
en cada una los mismos archivos:

| Archivo | Qué tiene |
|---|---|
| `tablas.py` | Las tablas de la base de datos (SQLAlchemy) |
| `peticiones.py` | Lo que la app le manda a la API, en JSON (Pydantic) |
| `respuestas.py` | Lo que la API le devuelve a la app, en JSON (Pydantic) |
| `rutas.py` | Los endpoints: leen la petición, consultan las tablas y responden |
| `consultas.py` | Lógica que lee la base y usan varias rutas (`cuentas/`: saldos y renglones) |
| `calculo.py` | Lógica pura, con pruebas unitarias (`bolsillos/`: cupo y estado de cada ciclo) |

`categorias/predefinidas.py` crea las `Categoría`s que todo usuario encuentra la primera vez.

`telegram/` es el [bot de Telegram](#bot-de-telegram): el webhook (`rutas.py`), qué responde
(`bot.py`), las propuestas y sus botones (`borradores.py`), y los dos servicios externos detrás de
interfaces, Telegram (`cliente_http.py`) y el modelo de IA (`gemini.py`).

`comun/` tiene lo que usan varias (colores, montos, buscar un registro del usuario) y
`sistema/` las rutas que no son del dominio (`/salud`, `/yo`). En la raíz queda la
infraestructura: `main.py` arma la app, `db.py`, `auth.py`, `config.py` y `errores.py`.

## Requisitos

- Docker corriendo (`sudo systemctl enable --now docker`)
- Node 22+ y [`uv`](https://docs.astral.sh/uv/)

## Primer arranque

```sh
npm install        # CLI de Supabase y utilidades del repo
npm run setup      # dependencias de api/ y web/, stack local, web/.env.local y migraciones
npm run usuario -- tu@correo.com 'tu-contraseña'
```

No hay registro público: el único usuario se crea con `npm run usuario`.

## Día a día

```sh
npm run stack      # levanta Postgres y Auth locales (si no están arriba)
npm run dev        # API en :8000 y web en :5173
```

Abre <http://localhost:5173>. Para usarla **desde el celular**, conéctalo a la misma wifi y
abre la dirección `Network` que imprime Vite (por ejemplo `http://192.168.1.12:5173`). Todo
sale por ese puerto: Vite reenvía `/api` a FastAPI y `/auth/v1` a Supabase.

Otros comandos, todos desde la raíz:

| Comando | Qué hace |
|---|---|
| `npm test` | Tests de la API contra el Postgres y el Auth locales |
| `npm --prefix web test` | Tests de las funciones puras del frontend |
| `cd api && uv run pytest tests_unitarios` | Tests de las funciones puras de la API, sin el stack |
| `npm run check` | Lint y tipos de `api/` y `web/` |
| `npm run migrar` | Aplica las migraciones pendientes a la base de desarrollo |
| `npm --prefix web run gen:api` | Regenera `web/src/api/schema.d.ts` tras cambiar la API |
| `npm run stack:stop` | Apaga el stack local (los datos se conservan) |

Para crear una migración tras cambiar un `tablas.py` (las revisiones se numeran a mano,
siguiendo la última de `api/migraciones/versions/`). Un `tablas.py` nuevo se importa también
en `api/migraciones/env.py`:

```sh
cd api && uv run alembic revision --autogenerate --rev-id 0003_slug -m "describe el cambio"
```

## Tests

Los tests de la API van a un solo seam: HTTP contra la API real, con un JWT real emitido por
el Supabase Auth local. Los tests usan su propia base de datos (`cuentas_claras_test`) dentro
del mismo Postgres, así que nunca tocan los datos de desarrollo.

Las funciones puras son la excepción: reciben datos y devuelven datos, sin base de datos ni
HTTP. Las del frontend en `web/src/lib/` (montos, fechas, aparición y similares) tienen pruebas
unitarias con el runner de Node (`npm --prefix web test`); las de la API, como
`bolsillos/calculo.py`, en `api/tests_unitarios/`, que corren sin el stack.

## Configuración

Sin configurar nada, la API apunta al stack local. Para otro entorno, define en `api/.env`:

| Variable | Por defecto |
|---|---|
| `DATABASE_URL` | `postgresql+psycopg://postgres:postgres@127.0.0.1:54322/postgres` |
| `SUPABASE_URL` | `http://127.0.0.1:54321` |
| `CORS_ORIGINS` | vacío (ningún origen de navegador; en local el proxy de Vite hace todo mismo origen) |
| `TELEGRAM_WEBHOOK_SECRET` | vacío (el webhook del bot de Telegram rechaza todas las peticiones) |
| `TELEGRAM_BOT_TOKEN` | vacío (el bot no envía respuestas) |
| `IA_HABILITADA` | `false` (ningún mensaje se envía a un modelo de IA) |
| `GEMINI_API_KEY`, `GEMINI_MODEL` | vacío. Con la IA habilitada hacen falta las dos; el modelo debe admitir el nivel de pensamiento `minimal` (por ejemplo `gemini-3.5-flash-lite`) |
| `LLM_MAXIMO_POR_MINUTO`, `LLM_MAXIMO_POR_DIA` | `10` y `100` mensajes por chat que llaman al modelo de IA |
| `VINCULAR_FALLOS_MAXIMOS`, `VINCULAR_VENTANA_MINUTOS` | `5` códigos inválidos por chat cada `10` minutos |

`CORS_ORIGINS` es la lista de orígenes del frontend que pueden llamar a la API, separados por
comas y sin barra final (por ejemplo `https://cuentas-claras-677.pages.dev,http://localhost:5173`).
Solo se permiten `GET`, `POST`, `PATCH` y `DELETE` con las cabeceras `Authorization` y
`Content-Type`, y no se habilitan credenciales: la sesión va en el JWT, no en cookies.

Y en `web/.env.local`: `VITE_SUPABASE_ANON_KEY` (lo escribe `npm run env`), y opcionalmente
`VITE_SUPABASE_URL` y `VITE_API_URL` cuando no se usa el proxy de Vite.

## Despliegue de la API (manual)

La API corre en Google Cloud Run contra el proyecto de Supabase de producción (ADR-0005). Esto
documenta el despliegue a mano; el automático desde `main` está en
[Despliegue automático](#despliegue-automático).

**Primera vez:** se hizo con un asistente interactivo (`scripts/desplegar-api.sh`) que ya se
retiró del repo; sigue en el historial de git. Cubría lo que solo puede hacer el dueño de las
cuentas: proyecto de Supabase de producción sin registro público, `DATABASE_URL` en Secret
Manager, proyecto de Google Cloud con facturación, el único usuario, las migraciones por el
pooler y el despliegue. Desde entonces despliega el CI.

**Imagen:** `api/Dockerfile` (Python 3.14 + `uv` con `uv.lock`, usuario no root, escucha en
`$PORT`). No lleva secretos: toda la configuración entra por variables de entorno. Para probarla
localmente contra el stack local: `docker build -t cuentas-claras-api api/` y luego
`docker run --rm --network host -e PORT=8080 cuentas-claras-api`.

**Región: `us-east4` (Virginia del Norte).** La capa gratuita de Cloud Run se aplica como un
descuento en dinero con precios del nivel 1 y se reparte entre todas las regiones; las regiones de
nivel 2 (como `southamerica-east1`, São Paulo) la consumen más rápido, y las de nivel 1 no. Entre
las de nivel 1, `us-east4` queda en el mismo lugar que la región `East US (North Virginia)` de
Supabase (AWS `us-east-1`), que es la más cercana a Colombia que ofrece Supabase gratis; como cada
request de la API hace varias consultas a la base, la latencia API↔base pesa más que la del
celular↔API. No se midió la latencia desde Colombia. Fuente: [Cloud Run pricing](https://cloud.google.com/run/pricing).

**Redespliegue** (requiere `gcloud` con sesión iniciada). Con `--update-*` y no `--set-*`, que
borraría las variables que no se nombran, como las del bot:

```sh
gcloud run deploy cuentas-claras-api --source api/ \
  --project <ID_PROYECTO> --region us-east4 \
  --min-instances 0 --max-instances 2 --memory 512Mi --allow-unauthenticated \
  --update-env-vars SUPABASE_URL=https://<REF>.supabase.co \
  --update-secrets DATABASE_URL=database-url:latest
```

`--allow-unauthenticated` es a propósito: Cloud Run no autentica, lo hace la API con el JWT de
Supabase (todo endpoint de negocio devuelve 401 sin sesión) y, en el webhook de Telegram, con su
secreto. `--max-instances 2` acota el gasto
ante un error o abuso.

**Variables de entorno en producción** (las mismas de [Configuración](#configuración)):

| Variable | Valor en producción |
|---|---|
| `DATABASE_URL` | Secreto `database-url` de Secret Manager (nunca en el repo ni en la imagen) |
| `SUPABASE_URL` | `https://<REF>.supabase.co` del proyecto de producción |
| `CORS_ORIGINS` | La URL del frontend desplegado, cuando exista. Con comas hay que cambiar el separador: `--update-env-vars "^@^CORS_ORIGINS=https://a.pages.dev,http://localhost:5173"` |
| Las del bot | Ver [Ponerlo en producción](#ponerlo-en-producción) |

### Pooler de conexiones de Supabase

La conexión directa (`db.<REF>.supabase.co`) es solo IPv6 en el plan gratuito y Cloud Run (y los
runners de GitHub Actions) salen por IPv4, así que la API y Alembic usan el pooler compartido,
que es IPv4. Se usa el **modo sesión (puerto 5432)** y la misma URL para ambos:

```
postgresql+psycopg://postgres.<REF>:<CONTRASEÑA_CODIFICADA>@aws-0-<región>.pooler.supabase.com:5432/postgres
```

- El usuario es `postgres.<REF>`, no `postgres`. El host `aws-<N>-<región>.pooler.supabase.com`
  no se puede deducir de la región: se copia del diálogo *Connect* del proyecto.
- La contraseña va codificada como URL si tiene caracteres reservados (`@`, `/`, `:`, `#`).
- El modo sesión se comporta como una conexión directa, así que psycopg 3, SQLAlchemy y Alembic
  funcionan sin cambios de código. En modo sesión cada conexión del pool de SQLAlchemy ocupa un
  cupo del pooler (por defecto 5 + 10 de desborde por instancia); con un solo usuario solo se
  abren una o dos, pero si apareciera el error de máximo de clientes, bájalo con `pool_size`.
- **No uses el modo transacción (6543) sin cambiar `create_engine`.** Supabase advierte que ese
  modo no soporta sentencias preparadas, y psycopg 3 las crea solas tras 5 ejecuciones de la
  misma consulta (`prepare_threshold`). Si algún día se pasa a 6543, hay que desactivarlas con
  `create_engine(..., connect_args={"prepare_threshold": None})`; ojo, `prepare_threshold=0`
  las activa en la primera ejecución, y poner el valor en la URL lo pasa como texto. Eso no se
  puede probar por el seam de la API (el stack local no tiene pooler), por eso no se adelantó.

Fuentes: [Connecting to your database](https://supabase.com/docs/guides/database/connecting-to-postgres)
(modos, IPv4/IPv6, formato de usuario y host, advertencia de sentencias preparadas) y
[Prepared statements](https://www.psycopg.org/psycopg3/docs/advanced/prepare.html) de psycopg 3.

### Arranque en frío

Medido el 2026-11-06 desde Colombia contra `us-east4`: el primer request tras ~16 min sin tráfico
tardó 3,6 s (`/salud`); los siguientes, ~0,2 s. Si en el uso real molesta, el plan B es Fly.io (ADR-0005).

## Despliegue del frontend (manual, Cloudflare Pages)

El frontend es el build estático de `web/`, publicado en Cloudflare Pages (proyecto
`cuentas-claras`, URL de producción <https://cuentas-claras-677.pages.dev>). Pages sirve
`index.html` para cualquier ruta que no sea un archivo, así que recargar o abrir directamente una
ruta interna (por ejemplo el detalle de una Cuenta) carga la app.

Primera vez: `npx wrangler login` (wrangler ya es dependencia del repo; abre el navegador y hay que
estar en el mismo computador). Si
`wrangler pages project create` falla con «workers.dev subdomain», el proyecto se crea igual por la
API de Cloudflare. Después publica el CI en cada push a `main`, y construye con las variables de
build:

| Variable de build | Valor en producción |
|---|---|
| `VITE_API_URL` | URL de Cloud Run (`URL_API`) |
| `VITE_SUPABASE_URL` | URL del proyecto de Supabase de producción (`SUPABASE_URL`) |
| `VITE_SUPABASE_ANON_KEY` | la *publishable key* de Supabase (es pública por diseño) |

El origen de Pages debe estar en `CORS_ORIGINS` de la API:

```sh
gcloud run services update cuentas-claras-api --region us-east4 --project <proyecto> \
  --update-env-vars "CORS_ORIGINS=https://cuentas-claras-677.pages.dev"
```

### Instalar como app (PWA)

Hay manifest e íconos (192 y 512 px, uno de ellos *maskable*, y el de iOS), sin service worker ni
modo offline. En Android: menú del navegador → «Instalar aplicación». En iOS (Safari): Compartir →
«Añadir a pantalla de inicio».

## Despliegue automático

Cada push a `main` ejecuta el CI (`.github/workflows/ci.yml`) y, solo si `api` y `web` pasan,
el trabajo `desplegar`, en este orden: migraciones de Alembic contra producción → imagen de la API
a Artifact Registry y nueva revisión de Cloud Run → frontend en Cloudflare Pages → verificación
(`/salud` responde `ok` y `/cuentas` sin sesión responde 401). Si un paso falla, los siguientes no
corren y Cloud Run sigue sirviendo la revisión anterior.

GitHub se autentica en Google Cloud con Workload Identity Federation: sin llaves de servicio. El
proveedor solo acepta tokens del repo `DevCris80/cuentas-claras` y de la rama `main`, y la cuenta
`github-deploy` solo puede publicar en Cloud Run y subir imágenes.

| Dónde | Nombre | Qué es |
|---|---|---|
| Secreto de GitHub | `DATABASE_URL` | URL de la base de producción por el pooler (la misma de Secret Manager) |
| Secreto de GitHub | `CLOUDFLARE_API_TOKEN` | Token con permiso *Cloudflare Pages: Edit* sobre la cuenta |
| Variable de GitHub | `GCP_PROJECT`, `GCP_WIF_PROVIDER`, `GCP_DEPLOY_SA` | Proyecto de Google Cloud, proveedor de identidad y cuenta de servicio de despliegue |
| Variable de GitHub | `URL_API`, `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY` | Valores públicos del build del frontend y de la verificación |
| Variable de GitHub | `CLOUDFLARE_ACCOUNT_ID` | Cuenta de Cloudflare |

**Regla de migraciones:** entre migrar y publicar la nueva revisión, la API anterior sigue
atendiendo contra el esquema nuevo. Cada migración debe ser compatible hacia atrás: primero lo
aditivo (columnas nuevas opcionales, tablas nuevas); borrar o renombrar se hace en dos despliegues.

### Sin backups

**No hay backups de la base de producción.** No se automatiza `pg_dump` en esta fase: es un riesgo
aceptado en ADR-0005. Las Cuentas con Saldo inicial se cargaron a mano en producción, así que no
existe una copia en desarrollo: si la base se pierde, se pierde todo lo registrado.

Para respaldar a mano, con la cadena de conexión del pooler del diálogo *Connect* de Supabase
(esquema `postgresql://`, sin `+psycopg`):

```sh
pg_dump "postgresql://postgres.<REF>:<CONTRASEÑA>@aws-0-<región>.pooler.supabase.com:5432/postgres" \
  --format=custom --file="cuentas-claras-$(date +%F).dump"
```

El archivo queda en el computador donde se ejecuta: hay que guardarlo fuera del repo.

### Ping diario

`.github/workflows/mantener-supabase.yml` llama a `/salud` todos los días (y a mano con
`workflow_dispatch`) para que el proyecto gratuito de Supabase no se pause por inactividad. Es
diario y no semanal porque un ping cada 7 días llega justo al umbral de pausa y el retraso normal
de los cron de GitHub alcanza para perder la carrera. Si el workflow falla, GitHub avisa por
correo: no es ruido, significa que la API o la base de producción no están respondiendo.

## Licencia

Distribuido bajo licencia [MIT](LICENSE).
