## Agent skills

### Issue tracker

GitHub Issues (via the `gh` CLI), on `DevCris80/cuentas-claras`. See `docs/agents/issue-tracker.md`.

### Domain docs

Single-context: `CONTEXT.md` at the repo root + `docs/adr/`. See `docs/agents/domain.md`.

### Diseño

Colores, tipografía, formato de montos, librerías de UI (`shadcn/ui`, `Sonner`, `Vaul`, `NumberFlow`) y restricciones anti-slop: `docs/diseno.md`. Los colores solo existen como variables de tema en `web/src/index.css`, sin hex sueltos. Todo monto que se escribe usa `CampoMonto`, no `type="number"`. Toda pantalla nueva o modificada debe respetar las restricciones anti-slop de `docs/diseno.md`.

## Development

Layout, setup and commands are in `README.md`. From the repo root:

- `npm test` — API tests (needs the local Supabase stack: `npm run stack`). Single file: `cd api && uv run pytest tests/test_x.py`.
- `npm run check` — lint and typecheck for `api/` and `web/`.
- After changing the API, regenerate the frontend types: `npm --prefix web run gen:api`.

Tests go at one seam only: HTTP against the real API with a real Supabase JWT (fixtures in `api/tests/conftest.py`). No ORM or database mocks. The frontend's pure logic in `web/src/lib/` (montos, fechas, aparición, etc.) is the exception: it has unit tests in `web/src/lib/*.test.ts`, run with `npm --prefix web test`. Domain identifiers in code are Spanish, as in `CONTEXT.md`.
