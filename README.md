# Cuentas Claras

App de finanzas personales de un solo usuario. El qué y el porqué están en
[`docs/cuentasclaras.md`](docs/cuentasclaras.md), el vocabulario en [`CONTEXT.md`](CONTEXT.md)
y las decisiones en [`docs/adr/`](docs/adr/).

## Estructura

| Carpeta | Qué es |
|---|---|
| `api/` | API en FastAPI (Python 3.14, `uv`), SQLAlchemy 2.0 y migraciones con Alembic |
| `web/` | Frontend en React + TypeScript (Vite), con tipos generados desde el OpenAPI de la API |
| `supabase/` | Configuración del stack local de Supabase: solo Postgres y Auth |
| `scripts/` | Utilidades de desarrollo |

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
| `npm run check` | Lint y tipos de `api/` y `web/` |
| `npm run migrar` | Aplica las migraciones pendientes a la base de desarrollo |
| `npm --prefix web run gen:api` | Regenera `web/src/api/schema.d.ts` tras cambiar la API |
| `npm run stack:stop` | Apaga el stack local (los datos se conservan) |

Para crear una migración tras cambiar `api/src/cuentas_claras_api/modelos.py` (las revisiones se
numeran a mano, siguiendo la última de `api/migraciones/versions/`):

```sh
cd api && uv run alembic revision --autogenerate --rev-id 0003_slug -m "describe el cambio"
```

## Tests

Un solo seam: HTTP contra la API real, con un JWT real emitido por el Supabase Auth local.
Los tests usan su propia base de datos (`cuentas_claras_test`) dentro del mismo Postgres, así
que nunca tocan los datos de desarrollo.

## Configuración

Sin configurar nada, la API apunta al stack local. Para otro entorno, define en `api/.env`:

| Variable | Por defecto |
|---|---|
| `DATABASE_URL` | `postgresql+psycopg://postgres:postgres@127.0.0.1:54322/postgres` |
| `SUPABASE_URL` | `http://127.0.0.1:54321` |
| `CORS_ORIGINS` | vacío (ningún origen de navegador; en local el proxy de Vite hace todo mismo origen) |

`CORS_ORIGINS` es la lista de orígenes del frontend que pueden llamar a la API, separados por
comas y sin barra final (por ejemplo `https://cuentas-claras.pages.dev,http://localhost:5173`).
Solo se permiten `GET`, `POST`, `PATCH` y `DELETE` con las cabeceras `Authorization` y
`Content-Type`, y no se habilitan credenciales: la sesión va en el JWT, no en cookies.

Y en `web/.env.local`: `VITE_SUPABASE_ANON_KEY` (lo escribe `npm run env`), y opcionalmente
`VITE_SUPABASE_URL` y `VITE_API_URL` cuando no se usa el proxy de Vite.
