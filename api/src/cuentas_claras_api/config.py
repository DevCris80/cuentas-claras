from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración por variables de entorno (o `api/.env`).

    Los valores por defecto apuntan al stack local de Supabase (`supabase start`),
    así que en desarrollo no hace falta configurar nada.
    """

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://postgres:postgres@127.0.0.1:54322/postgres"
    supabase_url: str = "http://127.0.0.1:54321"


@lru_cache
def get_settings() -> Settings:
    return Settings()
