import { fileURLToPath } from 'node:url'

import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// En desarrollo todo sale por un solo origen: Vite reenvía `/api` a FastAPI y
// `/auth/v1` al Supabase local. Así el celular solo necesita llegar a este puerto
// por la red local, y no hay CORS que configurar.
export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) },
  },
  server: {
    host: true,
    proxy: {
      '/api': {
        target: process.env.API_DEV_URL ?? 'http://127.0.0.1:8000',
        rewrite: (ruta) => ruta.replace(/^\/api/, ''),
      },
      '/auth/v1': 'http://127.0.0.1:54321',
    },
  },
})
