/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** URL de Supabase. Por defecto, el mismo origen de la app (proxy de Vite en desarrollo). */
  readonly VITE_SUPABASE_URL?: string
  readonly VITE_SUPABASE_ANON_KEY?: string
  /** URL base de la API. Por defecto `/api` (proxy de Vite en desarrollo). */
  readonly VITE_API_URL?: string
}
