#!/usr/bin/env bash
# Construye el frontend con las variables de producción y lo publica en Cloudflare Pages.
#
# Lee del `.env` de la raíz (lo escribe `npm run desplegar`) URL_API, SUPABASE_URL y
# SUPABASE_PUBLISHABLE_KEY. Requiere haber iniciado sesión con `npx wrangler login`.
set -euo pipefail

RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PROYECTO="${PAGES_PROYECTO:-cuentas-claras}"

[[ -f "$RAIZ/.env" ]] || { echo "Falta .env en la raíz. Corre primero 'npm run desplegar'." >&2; exit 1; }

# leer VARIABLE: valor de una sola variable del .env, sin exportar el resto a los subprocesos.
leer() { (source "$RAIZ/.env"; printf '%s' "${!1:-}"); }

URL_API="$(leer URL_API)"
SUPABASE_URL="$(leer SUPABASE_URL)"
SUPABASE_PUBLISHABLE_KEY="$(leer SUPABASE_PUBLISHABLE_KEY)"
for variable in URL_API SUPABASE_URL SUPABASE_PUBLISHABLE_KEY; do
  [[ -n "${!variable}" ]] || { echo "Falta $variable en .env." >&2; exit 1; }
done

cd "$RAIZ/web"
VITE_API_URL="$URL_API" \
VITE_SUPABASE_URL="$SUPABASE_URL" \
VITE_SUPABASE_ANON_KEY="$SUPABASE_PUBLISHABLE_KEY" \
  npm run build

cd "$RAIZ"
npx wrangler pages deploy web/dist --project-name "$PROYECTO" --branch main
