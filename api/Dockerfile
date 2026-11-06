# API de Cuentas Claras para Cloud Run (ADR-0005).
#
# Se construye desde `api/` (el contexto es esta carpeta):
#   docker build -t cuentas-claras-api api/
#
# La configuración llega solo por variables de entorno (`DATABASE_URL`, `SUPABASE_URL`, ...);
# la imagen no lleva ningún secreto ni `.env`.

# --- Construcción: instala las dependencias del lockfile en un venv ---------------------------
FROM python:3.14-slim AS construccion

COPY --from=ghcr.io/astral-sh/uv:0.11.14 /uv /usr/local/bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_NO_DEV=1

WORKDIR /app

# Primero solo las dependencias: esta capa se reutiliza mientras no cambie `uv.lock`.
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-install-project

COPY src ./src
RUN uv sync --locked --no-editable

# --- Imagen final: solo el venv y lo necesario para correr la API y las migraciones ------------
FROM python:3.14-slim

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin api

WORKDIR /app
COPY --from=construccion /app/.venv ./.venv
# Permite correr `alembic upgrade head` con la misma imagen y la misma `DATABASE_URL`.
COPY alembic.ini ./
COPY migraciones ./migraciones

USER api

# Cloud Run inyecta el puerto en $PORT (8080 por defecto).
EXPOSE 8080
CMD ["sh", "-c", "exec uvicorn cuentas_claras_api.main:app --host 0.0.0.0 --port ${PORT:-8080}"]
