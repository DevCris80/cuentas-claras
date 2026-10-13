---
status: accepted
---

# Supabase como Postgres y Auth gestionados, FastAPI conserva la capa de API

Usamos Supabase como Postgres gestionado y proveedor de Auth (login + JWT), en vez de un Postgres self-hosted por docker-compose con login/JWT propios. FastAPI sigue siendo la única capa de API — no exponemos la API autogenerada de Supabase (PostgREST) ni usamos Row Level Security como mecanismo de autorización. Elegimos esto porque cumple el requerimiento de "contraseña + JWT desde el inicio" sin escribir esa lógica a mano para un solo usuario, y porque conservar a FastAPI como dueño de la API mantiene el diseño de API como parte del valor de portafolio del proyecto.

## Considered Options

- Postgres self-hosted + JWT propio en FastAPI — descartado por el tiempo que toma construir auth a mano para un solo usuario.
- Supabase con PostgREST/RLS como API completa (cliente hablándole directo a la base) — descartado porque le quita al proyecto el trabajo de diseño de API que es parte de su valor de portafolio.

## Consequences

El frontend habla directo con Supabase Auth (`supabase-js`, solo el módulo de auth) para login y refresco de sesión, y envía el JWT a FastAPI en cada request. FastAPI nunca ve la contraseña ni expone un endpoint de login; todos los datos de negocio siguen pasando únicamente por FastAPI.

Las tablas de negocio viven en un esquema propio (`app`), no en `public`: Supabase expone `public` por PostgREST con la clave pública que viaja en el frontend, así que dejarlas ahí las haría legibles sin pasar por FastAPI.

Desarrollo y tests corren contra el stack local de Supabase (`supabase start`, en Docker). El proyecto gestionado en la nube se crea recién al desplegar.

El free tier de Supabase pausa proyectos tras ~1 semana de inactividad — riesgo a tener presente para un uso personal esporádico.
