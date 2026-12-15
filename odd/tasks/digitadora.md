# Feature: digitadora (custom amount keypad) and debt overpayment block

Branch `feature/digitadora` (base `0e6cc18`). Delivery: ask-on-risk. Runners: `npm --prefix web test` (pure functions in `web/src/lib/`), `cd api && uv run pytest` (HTTP seam; not runnable on this machine: no uv/Docker, runs in CI on the PR).

## Specs

- S1. Own keypad instead of the system keyboard on every amount field (`CampoMonto`), touch screens only: "quiero hacer como una propia digitadora en vez de que salga el keyboarda". Desktop keeps the physical keyboard and accepts a typed operation such as `12.000+3.500`.
- S2. Operations `+ − × ÷` with precedence (`10.000 + 2 × 5.000 = 20.000`), comma as decimal separator, Colombian format. The result is shown large with the operation below it (as in the Spendee screenshot: `2 000 COP` over `10000 - 8000 =`). "Listo" or saving leaves only the result; an incomplete operation (`5.000 +`) counts as `5.000`; a negative result is not accepted where the amount cannot be negative. Keys: digits, decimal, delete, `÷ × − +`.
- S3. Registering a movement uses the full screen layout of the screenshot: large amount on top, fields in the middle, keypad fixed at the bottom, save button. Other forms show the keypad at the bottom when the amount is tapped. App colors and typography (`docs/diseno.md`, anti-slop rules apply). No camera, no repeat, no tags or suggestions.
- S4. One "Saldo actual" button (a button, not a keypad key), styled as a Spendee tag chip, right under the amount (see L8), in movement and transfer forms. It writes the selected account's balance (transfer: origin account). When the destination is a debt it writes the amount owed: "cuando pagas una deuda, lo que quieres traer es el total a pagar".
- S5. A debt cannot be overpaid: "esa validacion de que debo 200.000 y pago 500.000 hay que hacerla no tiene sentido pagar de mas". Rejected in the UI and in the API, on create and on edit, for transfers into a debt and for income movements on a debt. Messages: "Solo debes $ 200.000" (cents only when present: "$ 200.000,50"), and "Esta deuda ya está al día" when nothing is owed. API status 422 with `{"detail": "<message>"}`.
- S6. The limit is the total registered balance of the debt. A payment dated before the debt's `fecha_saldo_inicial` passes (it does not change the balance). Editing a payment counts its own previous amount back. Deleting charges or correcting the initial balance stays unrestricted. Transfers between non-debt accounts and out of a debt stay unrestricted.

Assumption: an edit that does not increase the overpayment (lowering the amount or changing the description of an already overpaid debt) is allowed.

Out of scope: balance adjustment/reconciliation, tags, the existing "Debes" label for a positive debt balance.

## Tasks

| ID | Specs | What | Route | Status | Commit / evidence |
|----|-------|------|-------|--------|-------------------|
| T1 | S5, S6 | API rule and HTTP tests (`api/`) | delegated: Gemini 4 Hydrogen high (agy) | done | uncommitted; API 465/466, ruff, pyright pass |
| T2 | S1-S4 | Keypad, full screen movement form, "Saldo actual" (`web/`, `docs/diseno.md`) | delegated: Sonnet 5.5 high | done | uncommitted; web test 74/74, lint, typecheck, build pass |
| T3 | S5, S6 | UI validation (`web/`) | delegated: same writer as T2 | done | uncommitted; same evidence |
| T4 | all | Review | delegated: Opus 5.5 | done | no blocker; 2 Saldo actual defects and keypad focus fixed |

## Log

- L1 (2026-12-14): "quiero hacer como una propia digitadora en vez de que salga el keyboarda para sumar numeros quiero, que se pueda sumar restar y eso, como en la app de spendee, Tambien que  alla como opcion poner el valor actual de la cuenta."
- L2: grilling answers: "sí a todo"; "no una tecla" (Saldo actual is a button); "frenarlo en la pantalla y en la API"; "sí, frena transferencias e ingresos sobre la deuda".
- L3: "sí, arranca a construirlo. Pero entonces usa sonnet 5.5 para escribir y gemini 4 hydrogen, para escribir tu decide si en high ambos. Luego manda a opus 5.5 a revisar. Si es necesario hacer TDD, hazlo."
- L4: the working tree already had uncommitted changes not made by this feature (`.gitignore`, `CLAUDE.md`, `docs/agents/*`, `docs/cuentasclaras.md`): leave them out of every commit.
- L5: known conflict: `api/tests/test_deudas.py:398` pays 900000 on a debt of 350000; adjust that test.
- L6 (2026-12-14): Opus review fixes applied inline (RED 73/74, GREEN 74/74). Also: no "Saldo actual" for an expense on a debt or a transfer out of a debt. Commits blocked: git has no author identity on this machine. Native review assess pending the commits. Not tried on a real phone.
- L7 (2026-12-14): user: "termina lo que hace falta por testear." API 465/466 (failure test_cambiar_una_tarjeta_a_prestamo... is date dependent and fails on base too), unit 52, web 74/74. Browser run (mobile profile, local stack) covered keypad, precedence, Saldo actual, debt block, drawer form, desktop typing. Found and fixed: Saldo actual hidden behind the keypad (categories now one scrolling row). Not tried on a real phone. Windows: tests call npx without .cmd, so pass SUPABASE_ANON_KEY and SUPABASE_SERVICE_ROLE_KEY by env.
- L8 (2026-12-14): user: "no me gusta lo del deslizable, el saldo actual ponlo junto al monto, como en la imagen de etiqueta que te pase." S4 changed: the button sits right under the amount (movement and transfer forms); categories wrap again. Web 74/74, typecheck, lint; browser check at 390x844 and 360x740 passed.
- L9 (2026-12-14): tried on a real phone over the LAN ("funciona"). Fixed: focused amount outline clipped under the title. Added on request: "si mantengo oprimido el borrar que se borre todo". Web 75/75, typecheck, lint; touch check in the browser. Native review of the first candidate (base 0e6cc18, up to 681f8c3): declined by the user.
