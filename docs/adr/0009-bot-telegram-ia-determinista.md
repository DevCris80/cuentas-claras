---
status: accepted
---

# Bot de Telegram: IA acotada al primer turno y estado determinista en Postgres

El bot de Telegram vive como webhook síncrono dentro de la API FastAPI en Cloud Run (`POST /telegram/webhook`) y usa el modelo de IA (Gemini Flash, detrás del `Protocol` `ExtractorDeMovimiento`) **únicamente** para interpretar el primer mensaje en lenguaje natural (`es-CO` o `en`) con salida JSON estructurada (`response_schema`). La salida del modelo se trata como entrada no confiable, se revalida con Pydantic contra las `Cuenta`s y `Categoría`s reales del `Usuario`, y todo el flujo posterior —completar campos faltantes, confirmar, cancelar y corregir los últimos 10 `Movimiento`s— corre con botones inline, parsers deterministas en Python y estado persistido en Postgres (`esquema app`), sin llamadas adicionales al LLM. Elegimos este límite porque reduce costo y latencia, elimina bucles de alucinación al editar datos financieros y mantiene intactas las reglas de dominio de `crear_movimiento` y `modificar_movimiento`.

## Considered Options

- **Agente conversacional multi-turno (re-interpretar correcciones y datos faltantes con el LLM)** — descartado: cada corrección consumiría cuota del proveedor, añadiría latencia y abriría riesgo de alterar campos ya confirmados o inventar `Cuenta`s/`Categoría`s.
- **Servicio separado para el bot (o proceso con long polling)** — descartado: duplicaría despliegue, secretos y acceso al dominio. Mantenerlo en `api/` permite reutilizar directamente `crear_movimiento`, `modificar_movimiento` y la misma migración Alembic.
- **Responder `200` inmediato y procesar en `BackgroundTasks` (o guardar estado/rate limit en memoria o Redis)** — descartado: en Cloud Run con `--min-instances 0` (ADR-0005), la CPU se congela al cerrar la respuesta HTTP y la memoria se pierde entre instancias. Procesar síncronamente con timeouts cortos y persistir `update_id`, borradores y rate limit en Postgres evita dependencias nuevas (Redis) y soporta reintentos y doble clic con `SELECT ... FOR UPDATE`.
- **Soportar `Deuda`, `Transferencia` y `Bolsillo` desde v1** — descartado: complica la extracción y los casos borde (tarjetas de crédito, recargas, cuota de manejo). En v1 se cubre solo `gasto`/`ingreso` en cuentas `digital`/`efectivo` y el resto se rechaza explícitamente mandando a la app; la calidad de esos rechazos se verifica en la suite de 110 evals bilingües.

## Consequences

- El bot nunca persiste un `Movimiento` sin pulsar **Confirmar**; los borradores vencen a las 24 h y toda acción inline usa `callback_data` opaco (≤ 64 bytes) validado en servidor contra el `chat_id` propietario.
- La seguridad del borde queda *fail-closed* sin tocar el CI: si faltan `TELEGRAM_WEBHOOK_SECRET` o `IA_HABILITADA=true`, el webhook rechaza peticiones o desactiva llamadas al modelo sin redesplegar. Los códigos de vinculación 1:1 se almacenan solo como hash SHA-256 con vigencia de 10 minutos.
- La calidad de extracción se mide fuera de `pytest`/CI con un dataset versionado de 110 casos (`api/evals/`, ~70 % `es-CO` / ~30 % `en`) evaluado tras la revalidación real, lo que permite cambiar de modelo o prompt detrás de `ExtractorDeMovimiento` con evidencia comparable.
- Queda fuera de v1 la edición de movimientos más antiguos que los últimos 10 registrados por el bot y la eliminación de movimientos (ambos se hacen en la app).
