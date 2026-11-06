---
status: accepted
---

# Despliegue: API en Cloud Run, frontend en Cloudflare Pages, Supabase gestionado

La API (FastAPI) corre en Google Cloud Run como contenedor que escala a cero; el frontend (`web/`) se sirve como sitio estático desde Cloudflare Pages; la base de datos y el Auth son el proyecto gestionado de Supabase (ADR-0002). Cada push a `main` que pasa CI despliega los tres. Elegimos Cloud Run porque el uso real es "anotar un gasto en el momento desde el celular": necesita un arranque en frío de pocos segundos, y la capa gratuita de Cloud Run lo da sin que la API quede dormida durante minutos como pasa con el plan gratuito de Render.

## Considered Options

- Fly.io para la API — es el plan B si el arranque en frío de Cloud Run molesta en el uso real; también despliega desde un `Dockerfile`, así que cambiar no obliga a tocar la API.
- Render o Railway — descartados: el plan gratuito de Render duerme la API tras ~15 min sin uso y el primer request tarda decenas de segundos.
- Servir `web/` dentro del contenedor de la API — descartado: acopla dos ciclos de despliegue distintos y pierde el CDN. A cambio, la API necesita CORS.
- Reescribir la API en Java/Spring Boot, .NET o Rust — descartado: el arranque en frío de la JVM va contra el caso de uso, y las fases 3 y 4 (`pandas`/`openpyxl`, OCR de PDF, SDKs de IA) son las que menos fricción tienen en Python. Costaba rehacer las 7 rebanadas de la Fase 1 sin dar funcionalidad nueva.

## Consequences

- La API ya no vive detrás del proxy de Vite: necesita CORS con la lista de orígenes permitidos configurable por entorno, y el build del frontend recibe `VITE_API_URL`, `VITE_SUPABASE_URL` y `VITE_SUPABASE_ANON_KEY`.
- Cloud Run (y los runners de GitHub Actions) salen por IPv4 y la conexión directa a la base de Supabase es IPv6: la API y las migraciones usan el pooler de conexiones de Supabase.
- Las migraciones de Alembic corren contra la base de producción en cada despliegue, antes de publicar la nueva revisión de la API.
- El free tier de Supabase pausa proyectos tras ~1 semana sin actividad (ADR-0002). Un GitHub Action semanal llama a `/salud`, que ejecuta una consulta real a la base, para mantenerlo despierto.
- **Riesgo aceptado: sin backups.** El free tier no incluye backups descargables y decidimos no montar un `pg_dump` programado por ahora. Si la base se pierde o se corrompe, los datos reales no se recuperan. Se revisa cuando haya meses de historial cargado.
- La instalación como PWA se limita a manifest e íconos: sin service worker ni modo offline.
