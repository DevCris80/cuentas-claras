#!/usr/bin/env bash
#
# Asistente interactivo del primer despliegue de la API (issue #11, ADR-0005).
# Guía los pasos que solo puede hacer el dueño de las cuentas: Supabase de producción, Google
# Cloud con facturación, el usuario único, las migraciones por el pooler y el despliegue en
# Cloud Run. Uso: `bash scripts/desplegar-api.sh` (o `npm run desplegar`).
# No escribe secretos en el repo: solo valores no secretos, en ~/.local/state/cuentas-claras/.
#
# Todo lo que está antes de "STAGES" es la biblioteca del asistente (comparte UX con
# cualquier otro asistente): no se edita a mano. Las etapas van debajo.

set -euo pipefail

# ──────────────────────────────────────────────────────────────────────────
# Wizard library: delightful, consistent UX, identical across every wizard.
# ──────────────────────────────────────────────────────────────────────────

if [[ -t 1 ]] && command -v tput >/dev/null 2>&1 && [[ "$(tput colors 2>/dev/null || echo 0)" -ge 8 ]]; then
  BOLD=$(tput bold); DIM=$(tput dim); RESET=$(tput sgr0)
  BLUE=$(tput setaf 4); GREEN=$(tput setaf 2); YELLOW=$(tput setaf 3)
else
  BOLD=""; DIM=""; RESET=""; BLUE=""; GREEN=""; YELLOW=""
fi

# Author sets this at the top of the stages section.
TOTAL_STAGES=0

_STAGE_INDEX=0
ENV_FILE="${ENV_FILE:-.env}"
WRITTEN_ENV=()    # KEYs written to ENV_FILE this run
WRITTEN_SECRET=() # secret NAMEs set this run
SKIPPED=()        # things we couldn't do (e.g. gh missing)

# _clear wipes the terminal so only the current step is on screen. No-op when
# output isn't a terminal, so piped logs stay readable.
_clear() {
  [[ -t 1 ]] || return 0
  if command -v tput >/dev/null 2>&1 && tput clear 2>/dev/null; then return 0; fi
  printf '\033[2J\033[3J\033[H'
}

# banner "Title" shows the opening frame: what this wizard does.
banner() {
  _clear
  printf '\n%s%s  %s%s\n' "$BOLD" "$BLUE" "$1" "$RESET"
  printf '%s  %s stages%s\n\n' "$DIM" "$TOTAL_STAGES" "$RESET"
  printf '%s  You drive the browser; this wizard tells you exactly what to do and\n' "$DIM"
  printf '  captures the values you copy back. Stop any time with Ctrl-C and re-run\n'
  printf '  later, since it remembers values already saved.%s\n' "$RESET"
  pause "Ready to start?"
}

# stage "Name" clears the screen, then announces a stage and shows progress.
# Clearing keeps only the current step on screen.
stage() {
  _clear
  _STAGE_INDEX=$((_STAGE_INDEX + 1))
  printf '\n%s%s▸ Stage %s/%s · %s%s\n' \
    "$BOLD" "$BLUE" "$_STAGE_INDEX" "$TOTAL_STAGES" "$1" "$RESET"
}

# say "..." prints a plain instruction line.
say()  { printf '  %s\n' "$1"; }
# step "..." is a numbered-feeling action the human takes in the browser.
step() { printf '  %s•%s %s\n' "$BLUE" "$RESET" "$1"; }
note() { printf '  %s%s%s\n' "$DIM" "$1" "$RESET"; }
warn() { printf '  %s⚠ %s%s\n' "$YELLOW" "$1" "$RESET"; }

# open_url URL opens it in the human's browser, cross-platform incl. WSL.
open_url() {
  local url="$1"
  printf '  %s↗ opening%s %s\n' "$GREEN" "$RESET" "$url"
  { if   command -v wslview     >/dev/null 2>&1; then wslview "$url"
    elif command -v explorer.exe >/dev/null 2>&1; then explorer.exe "$url"
    elif command -v xdg-open    >/dev/null 2>&1; then xdg-open "$url"
    elif command -v open        >/dev/null 2>&1; then open "$url"
    else false; fi
  } >/dev/null 2>&1 || warn "couldn't open a browser, so visit it manually: $url"
}

# pause "msg" waits for the human to confirm they've done the manual part.
pause() {
  printf '  %s%s%s ' "$DIM" "${1:-Press Enter to continue}" "$RESET"
  read -r _ || true
}

# confirm "question" is a y/N gate; returns success on yes.
confirm() {
  local reply=""
  printf '  %s? %s [y/N] ' "$YELLOW" "$1"
  read -r reply || true
  [[ "$reply" =~ ^[Yy] ]]
}

# _existing KEY: current value of KEY in ENV_FILE, if any, with write_env's single
# quotes or a plain dotenv double-quoted value undone.
_existing() {
  [[ -f "$ENV_FILE" ]] || return 1
  local line value sq="'\\''"; line=$(grep -E "^${1}=" "$ENV_FILE" | tail -n1) || return 1
  value="${line#*=}"
  if [[ "$value" == \'*\' ]]; then value="${value:1:${#value}-2}"; value="${value//"$sq"/\'}"
  elif [[ "$value" == \"*\" ]]; then
    value="${value:1:${#value}-2}"
    [[ "$value" == *[\\\$\"]* ]] && return 1   # escapes, $ or ": can't decode safely; ask again
  fi
  printf '%s' "$value"
}

# ask KEY "Prompt" reads a value into $KEY. Offers the existing .env value as
# a default on re-runs (Enter keeps it). Visible input (non-secret), edited
# with Readline. Fails at EOF with no input.
ask() {
  local key="$1" prompt="$2" current input s=$'\001' e=$'\002' p rc=0
  current=$(_existing "$key" || true)
  # Readline needs the colour codes wrapped in \001..\002 to place the cursor.
  p="  $s$BOLD$e$prompt$s$RESET$e "
  [[ -n "$current" ]] && p+="$s$DIM$e[Enter keeps current]$s$RESET$e "
  read -e -r -p "$p" input || rc=1
  if (( rc )) && [[ -z "$input" ]]; then return 1; fi
  [[ -z "$input" && -n "$current" ]] && input="$current"
  printf -v "$key" '%s' "$input"
}

# ask_secret KEY "Prompt" is like ask, but input is hidden.
ask_secret() {
  local key="$1" prompt="$2" current input rc=0
  current=$(_existing "$key" || true)
  if [[ -n "$current" ]]; then
    printf '  %s%s%s %s[Enter keeps current]%s ' "$BOLD" "$prompt" "$RESET" "$DIM" "$RESET"
  else
    printf '  %s%s%s ' "$BOLD" "$prompt" "$RESET"
  fi
  read -rs input || rc=1
  printf '\n'
  if (( rc )) && [[ -z "$input" ]]; then return 1; fi
  [[ -z "$input" && -n "$current" ]] && input="$current"
  printf -v "$key" '%s' "$input"
}

# write_env KEY VALUE upserts KEY='VALUE' into ENV_FILE (replaces any existing
# line) and sets $KEY. Idempotent. Creates ENV_FILE at mode 0600; writes through
# a symlink and keeps an existing file's mode.
write_env() {
  local key="$1" value="$2" tmp sq="'\\''"
  [[ -e "$ENV_FILE" ]] || (umask 077 && : > "$ENV_FILE")
  tmp=$(mktemp)
  grep -vE "^${key}=" "$ENV_FILE" > "$tmp" || true
  printf "%s='%s'\n" "$key" "${value//\'/$sq}" >> "$tmp"
  cat "$tmp" > "$ENV_FILE"
  rm -f "$tmp"
  printf -v "$key" '%s' "$value"
  WRITTEN_ENV+=("$key")
  printf '  %s✓ wrote%s %s → %s\n' "$GREEN" "$RESET" "$key" "$ENV_FILE"
}

# set_secret NAME VALUE sets a GitHub Actions repo secret via gh. Falls back
# to a warning (and records it) if gh is unavailable or unauthenticated.
set_secret() {
  local name="$1" value="$2"
  if command -v gh >/dev/null 2>&1 && gh auth status >/dev/null 2>&1; then
    if printf '%s' "$value" | gh secret set "$name" >/dev/null 2>&1; then
      WRITTEN_SECRET+=("$name")
      printf '  %s✓ set%s GitHub secret %s\n' "$GREEN" "$RESET" "$name"
      return
    fi
  fi
  SKIPPED+=("GitHub secret $name (set it manually: gh secret set $name)")
  warn "skipped GitHub secret $name: gh not ready; set it later"
}

# set_var NAME VALUE sets a GitHub Actions repo variable (non-secret).
set_var() {
  local name="$1" value="$2"
  if command -v gh >/dev/null 2>&1 && gh auth status >/dev/null 2>&1; then
    if gh variable set "$name" --body "$value" >/dev/null 2>&1; then
      printf '  %s✓ set%s GitHub variable %s\n' "$GREEN" "$RESET" "$name"
      return
    fi
  fi
  SKIPPED+=("GitHub variable $name")
  warn "skipped GitHub variable $name, gh not ready; set it later"
}

# finish clears, then shows a closing summary of everything configured.
finish() {
  _clear
  printf '\n%s%s  ✓ Setup complete%s\n' "$BOLD" "$GREEN" "$RESET"
  (( ${#WRITTEN_ENV[@]} ))    && note "wrote ${#WRITTEN_ENV[@]} value(s) to $ENV_FILE: ${WRITTEN_ENV[*]}"
  (( ${#WRITTEN_SECRET[@]} )) && note "set ${#WRITTEN_SECRET[@]} GitHub secret(s): ${WRITTEN_SECRET[*]}"
  if (( ${#SKIPPED[@]} )); then
    printf '\n'; warn "still to do by hand:"
    for s in "${SKIPPED[@]}"; do note "  - $s"; done
  fi
  printf '\n'
}

# ──────────────────────────────────────────────────────────────────────────
# STAGES: author this section. One stage() per step the human takes.
# Replace the example below. Set TOTAL_STAGES to match the stages you write.
# Keep every stage inside run_wizard and the last line as is: bash then parses
# the whole file before the first prompt, so an edit mid-run can't break it.
# ──────────────────────────────────────────────────────────────────────────

run_wizard() {

TOTAL_STAGES=9

# Valores no secretos que el asistente recuerda entre ejecuciones. Viven FUERA del repo y los
# secretos (contraseñas, claves, DATABASE_URL) nunca se escriben a disco: se piden de nuevo.
ENV_FILE="${ENV_FILE:-${XDG_STATE_HOME:-$HOME/.local/state}/cuentas-claras/despliegue.env}"
mkdir -p "$(dirname "$ENV_FILE")"
chmod 700 "$(dirname "$ENV_FILE")"

RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SERVICIO="cuentas-claras-api"
SECRETO="database-url"
# Región de Cloud Run: us-east4 (Virginia del Norte), de nivel de precios 1, que es la base de
# la capa gratuita, y en el mismo lugar que la región "East US (North Virginia)" de Supabase.
# Ver la sección de despliegue del README.
REGION="${REGION:-us-east4}"
MAX_INSTANCIAS=2

# correr CMD...: muestra el comando y lo ejecuta; si falla, detiene el asistente.
correr() {
  printf '  %s$ %s%s\n' "$DIM" "$*" "$RESET"
  "$@"
}

# codificar_url TEXTO: codifica un texto para usarlo dentro de una URL (contraseñas con @, / ...).
codificar_url() {
  TEXTO="$1" node -e 'process.stdout.write(encodeURIComponent(process.env.TEXTO))'
}

banner "Cuentas Claras · API en Cloud Run con Supabase de producción"

# ── 1 ────────────────────────────────────────────────────────────────────
stage "Herramientas y sesión de Google Cloud"
say "Necesitas en este computador: gcloud, node, uv y curl."
faltan=()
for herramienta in gcloud node uv curl; do
  command -v "$herramienta" >/dev/null 2>&1 || faltan+=("$herramienta")
done
if (( ${#faltan[@]} )); then
  warn "Faltan: ${faltan[*]}"
  say "gcloud se instala desde https://cloud.google.com/sdk/docs/install"
  say "uv desde https://docs.astral.sh/uv/ y node 22+ desde https://nodejs.org"
  exit 1
fi
say "Todo instalado."
if [[ -z "$(gcloud auth list --filter=status:ACTIVE --format='value(account)' 2>/dev/null)" ]]; then
  say "Aún no has iniciado sesión en Google Cloud. Se abrirá el navegador."
  pause "Enter para iniciar sesión con tu cuenta de Google"
  correr gcloud auth login
fi
CUENTA_GCLOUD=$(gcloud auth list --filter=status:ACTIVE --format='value(account)')
say "Sesión activa: $CUENTA_GCLOUD"
confirm "¿Es la cuenta con la que quieres pagar/usar Google Cloud?" || { say "Corre 'gcloud auth login' con la cuenta correcta y vuelve a empezar."; exit 1; }

# ── 2 ────────────────────────────────────────────────────────────────────
stage "Supabase: crear el proyecto de producción"
say "Este proyecto es distinto del de desarrollo local. Empieza vacío."
open_url "https://supabase.com/dashboard/new"
step "Elige tu organización (o crea una) y ponle de nombre 'cuentas-claras'."
step "Genera una contraseña de base de datos fuerte (botón 'Generate password') y guárdala"
step "en tu gestor de contraseñas. No se puede volver a ver; si la pierdes, se restablece."
step "Region: 'East US (North Virginia)'. Es la más cercana a Cloud Run us-east4."
step "Plan: Free. Pulsa 'Create new project' y espera a que termine de crearse."
pause "Enter cuando el proyecto esté creado y abierto en el navegador"
step "La referencia del proyecto está en la URL del navegador:"
note "https://supabase.com/dashboard/project/<REFERENCIA>   (20 letras minúsculas)"
ask SUPABASE_REF "Referencia del proyecto:"
[[ "$SUPABASE_REF" =~ ^[a-z]{20}$ ]] || warn "No tiene el formato habitual (20 letras minúsculas). Revisa que no sea un error."
write_env SUPABASE_REF "$SUPABASE_REF"
write_env SUPABASE_URL "https://${SUPABASE_REF}.supabase.co"
ask_secret CLAVE_BD "Contraseña de base de datos que acabas de crear (oculta):"

# ── 3 ────────────────────────────────────────────────────────────────────
stage "Supabase: llaves de API y registro público desactivado"
open_url "https://supabase.com/dashboard/project/${SUPABASE_REF}/settings/api-keys"
step "Pestaña 'Publishable and secret API keys'."
step "Copia la 'Publishable key' (empieza con sb_publishable_). Es pública por diseño."
ask SUPABASE_PUBLISHABLE_KEY "Publishable key:"
write_env SUPABASE_PUBLISHABLE_KEY "$SUPABASE_PUBLISHABLE_KEY"
step "En la misma pantalla, en 'Secret keys', revela y copia la 'default' (sb_secret_...)."
warn "Es secreta: con ella se crea el usuario. No se guarda en ningún archivo."
ask_secret SUPABASE_SERVICE_ROLE_KEY "Secret key (oculta):"
printf '\n'
open_url "https://supabase.com/dashboard/project/${SUPABASE_REF}/auth/providers"
step "Authentication → Sign In / Providers → 'User Signups'."
step "Desactiva 'Allow new users to sign up' y pulsa 'Save changes'."
note "Si la interfaz cambió, busca el interruptor 'Allow new users to sign up'."
pause "Enter cuando lo hayas guardado"
say "Comprobando que el registro público quedó desactivado..."
ajustes=$(curl -fsS "${SUPABASE_URL}/auth/v1/settings" -H "apikey: ${SUPABASE_PUBLISHABLE_KEY}") \
  || { warn "No se pudo leer ${SUPABASE_URL}/auth/v1/settings. Revisa la referencia y la publishable key."; exit 1; }
if [[ "$ajustes" == *'"disable_signup":true'* ]]; then
  say "${GREEN}✓${RESET} Registro público desactivado."
else
  warn "El registro público sigue activo. Desactívalo y vuelve a correr el asistente."
  exit 1
fi

# ── 4 ────────────────────────────────────────────────────────────────────
stage "Supabase: URL del pooler de conexiones → DATABASE_URL"
say "La conexión directa a Supabase es solo IPv6 y Cloud Run (y GitHub Actions) salen por IPv4,"
say "así que se usa el pooler en MODO SESIÓN (puerto 5432): compatible con psycopg y Alembic."
open_url "https://supabase.com/dashboard/project/${SUPABASE_REF}?showConnect=true"
step "Si no se abrió el diálogo, pulsa el botón 'Connect' arriba."
step "Pestaña 'Connection String' → 'Method': 'Session pooler'."
step "En la cadena, copia SOLO el host: aws-<N>-<región>.pooler.supabase.com"
note "El usuario será postgres.${SUPABASE_REF} y el puerto 5432; el asistente los arma."
ask POOLER_HOST "Host del pooler:"
POOLER_HOST="${POOLER_HOST#*@}"; POOLER_HOST="${POOLER_HOST%%:*}"
[[ "$POOLER_HOST" == *.pooler.supabase.com ]] || { warn "El host debe terminar en .pooler.supabase.com"; exit 1; }
write_env POOLER_HOST "$POOLER_HOST"
DATABASE_URL="postgresql+psycopg://postgres.${SUPABASE_REF}:$(codificar_url "$CLAVE_BD")@${POOLER_HOST}:5432/postgres"
say "Probando la conexión por el pooler..."
if DATABASE_URL="$DATABASE_URL" uv run --project "$RAIZ/api" python -c \
  'import os; from sqlalchemy import create_engine, text; print("  SELECT 1 ->", create_engine(os.environ["DATABASE_URL"]).connect().execute(text("select 1")).scalar())'; then
  say "${GREEN}✓${RESET} Conexión correcta."
else
  warn "No se pudo conectar. Revisa la contraseña de la base y el host del pooler."
  exit 1
fi

# ── 5 ────────────────────────────────────────────────────────────────────
stage "Google Cloud: proyecto y facturación"
say "Cloud Run exige una cuenta de facturación activa, aunque el uso quepa en la capa gratuita."
open_url "https://console.cloud.google.com/projectcreate"
step "Nombre: 'cuentas-claras'. Anota el ID del proyecto (debajo del nombre; es único, p. ej. cuentas-claras-123456)."
step "Si es tu primera vez, acepta los términos de servicio que te pida Google Cloud."
step "Pulsa 'Create' y espera a que termine."
ask GCP_PROJECT "ID del proyecto de Google Cloud:"
write_env GCP_PROJECT "$GCP_PROJECT"
open_url "https://console.cloud.google.com/billing/linkedaccount?project=${GCP_PROJECT}"
step "Vincula una cuenta de facturación al proyecto (créala si no tienes: pide una tarjeta)."
step "Para limitar sorpresas, en Billing → Budgets & alerts crea un presupuesto de, por ejemplo, 5 USD."
pause "Enter cuando el proyecto tenga la facturación vinculada"
correr gcloud config set project "$GCP_PROJECT"
if [[ "$(gcloud billing projects describe "$GCP_PROJECT" --format='value(billingEnabled)' 2>/dev/null)" == "True" ]]; then
  say "${GREEN}✓${RESET} Facturación habilitada."
else
  warn "No se ve la facturación habilitada en $GCP_PROJECT. Vincúlala y vuelve a empezar."
  exit 1
fi

# ── 6 ────────────────────────────────────────────────────────────────────
stage "Google Cloud: habilitar APIs y guardar DATABASE_URL en Secret Manager"
say "Se habilitan Cloud Run, Secret Manager, Artifact Registry y Cloud Build (puede tardar un minuto)."
correr gcloud services enable run.googleapis.com secretmanager.googleapis.com \
  artifactregistry.googleapis.com cloudbuild.googleapis.com --project "$GCP_PROJECT"
say "Guardando DATABASE_URL como secreto '$SECRETO' (entra por stdin, no queda en ningún archivo)."
if gcloud secrets describe "$SECRETO" --project "$GCP_PROJECT" >/dev/null 2>&1; then
  say "El secreto ya existe: se agrega una versión nueva."
  printf '%s' "$DATABASE_URL" | correr gcloud secrets versions add "$SECRETO" --data-file=- --project "$GCP_PROJECT"
else
  printf '%s' "$DATABASE_URL" | correr gcloud secrets create "$SECRETO" --data-file=- \
    --replication-policy=automatic --project "$GCP_PROJECT"
fi
NUMERO_PROYECTO=$(gcloud projects describe "$GCP_PROJECT" --format='value(projectNumber)')
CUENTA_SERVICIO="${NUMERO_PROYECTO}-compute@developer.gserviceaccount.com"
say "Dando acceso de lectura al secreto a la cuenta con la que corre Cloud Run ($CUENTA_SERVICIO)."
correr gcloud secrets add-iam-policy-binding "$SECRETO" --project "$GCP_PROJECT" \
  --member "serviceAccount:${CUENTA_SERVICIO}" --role roles/secretmanager.secretAccessor >/dev/null

# ── 7 ────────────────────────────────────────────────────────────────────
stage "Producción: crear tu único usuario"
say "Es el mismo mecanismo que en local (scripts/crear-usuario.mjs) apuntado a producción."
say "Con el registro público desactivado, este será el único usuario que pueda entrar."
ask USUARIO_EMAIL "Correo del usuario:"
write_env USUARIO_EMAIL "$USUARIO_EMAIL"
ask_secret USUARIO_CLAVE "Contraseña (oculta; mínimo 6 caracteres):"
if SUPABASE_URL="$SUPABASE_URL" SUPABASE_SERVICE_ROLE_KEY="$SUPABASE_SERVICE_ROLE_KEY" \
  node "$RAIZ/scripts/crear-usuario.mjs" "$USUARIO_EMAIL" "$USUARIO_CLAVE"; then
  :
else
  warn "No se creó el usuario. Si ya existía de una ejecución anterior, puedes continuar."
  confirm "¿Continuar de todos modos?" || exit 1
fi

# ── 8 ────────────────────────────────────────────────────────────────────
stage "Producción: aplicar las migraciones por el pooler"
say "Alembic usa la misma DATABASE_URL (pooler, modo sesión) que usará la API."
confirm "¿Aplicar 'alembic upgrade head' a la base de PRODUCCIÓN?" || { say "Cancelado."; exit 1; }
( cd "$RAIZ/api" && DATABASE_URL="$DATABASE_URL" uv run alembic upgrade head )
say "${GREEN}✓${RESET} Migraciones aplicadas."

# ── 9 ────────────────────────────────────────────────────────────────────
stage "Cloud Run: desplegar la API y verificarla"
say "Región: $REGION · mínimo 0 instancias · máximo $MAX_INSTANCIAS."
say "Construye la imagen con api/Dockerfile en Cloud Build (la primera vez te pedirá crear"
say "un repositorio de Artifact Registry: responde que sí)."
say "CORS_ORIGINS: orígenes del frontend que pueden llamar a la API, separados por comas."
note "Aún no existe el frontend desplegado: déjalo vacío; se agrega después con --update-env-vars."
ask CORS_ORIGINS "Orígenes permitidos (Enter para ninguno):"
[[ -z "$CORS_ORIGINS" ]] || write_env CORS_ORIGINS "$CORS_ORIGINS"
# El prefijo ^@^ cambia el separador a @ para que las comas de CORS_ORIGINS no partan la lista.
variables="^@^SUPABASE_URL=${SUPABASE_URL}"
[[ -z "$CORS_ORIGINS" ]] || variables+="@CORS_ORIGINS=${CORS_ORIGINS}"
confirm "¿Desplegar ahora?" || { say "Cancelado."; exit 1; }
correr gcloud run deploy "$SERVICIO" \
  --source "$RAIZ/api" \
  --project "$GCP_PROJECT" \
  --region "$REGION" \
  --min-instances 0 \
  --max-instances "$MAX_INSTANCIAS" \
  --memory 512Mi \
  --allow-unauthenticated \
  --set-env-vars "$variables" \
  --set-secrets "DATABASE_URL=${SECRETO}:latest"
URL_API=$(gcloud run services describe "$SERVICIO" --project "$GCP_PROJECT" --region "$REGION" --format='value(status.url)')
write_env URL_API "$URL_API"
printf '\n'
say "URL pública: $URL_API"
say "GET /salud:"
curl -sS -w '  -> HTTP %{http_code} en %{time_total}s\n' "$URL_API/salud"
say "GET /cuentas sin sesión (debe ser 401):"
curl -sS -o /dev/null -w '  -> HTTP %{http_code}\n' "$URL_API/cuentas"
say "GET /cuentas con tu sesión real de producción:"
token=$(SUPABASE_URL="$SUPABASE_URL" KEY="$SUPABASE_PUBLISHABLE_KEY" CORREO="$USUARIO_EMAIL" CLAVE="$USUARIO_CLAVE" node -e '
  fetch(`${process.env.SUPABASE_URL}/auth/v1/token?grant_type=password`, {
    method: "POST",
    headers: { apikey: process.env.KEY, "Content-Type": "application/json" },
    body: JSON.stringify({ email: process.env.CORREO, password: process.env.CLAVE }),
  }).then((r) => r.json()).then((d) => process.stdout.write(d.access_token ?? ""))') || token=""
if [[ -n "$token" ]]; then
  curl -sS -H "Authorization: Bearer $token" -w '\n  -> HTTP %{http_code}\n' "$URL_API/cuentas"
else
  warn "No se pudo iniciar sesión en producción para probar el endpoint protegido."
fi
printf '\n'
say "Arranque en frío: Cloud Run apaga la instancia tras unos ~15 min sin tráfico."
if confirm "¿Esperar 16 minutos y medir el primer request? (puedes dejar la terminal abierta)"; then
  for ((resta = 16; resta > 0; resta--)); do
    printf '\r  %sfaltan %s min... %s' "$DIM" "$resta" "$RESET"
    sleep 60
  done
  printf '\n'
  curl -sS -o /dev/null -w '  Primer request tras la inactividad: HTTP %{http_code} en %{time_total}s\n' "$URL_API/salud"
  note "Anota este tiempo en el issue #11. Si molesta, el plan B es Fly.io (ADR-0005)."
else
  SKIPPED+=("Medir el primer request tras ~15 min sin tráfico: curl -sS -o /dev/null -w '%{time_total}s\\n' $URL_API/salud")
fi

finish
}

run_wizard "$@"; exit
