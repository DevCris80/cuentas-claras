from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from pydantic import PositiveInt, SecretStr, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración por variables de entorno (o `api/.env`).

    Los valores por defecto apuntan al stack local de Supabase (`supabase start`),
    así que en desarrollo no hace falta configurar nada.
    """

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://postgres:postgres@127.0.0.1:54322/postgres"
    supabase_url: str = "http://127.0.0.1:54321"
    # Orígenes de navegador que pueden llamar a la API, separados por comas. En desarrollo
    # local el proxy de Vite hace que todo sea mismo origen y no hace falta ninguno.
    cors_origins: Annotated[list[str], NoDecode] = []
    # El `secret_token` registrado con `setWebhook`. Sin él, el webhook rechaza todo.
    telegram_webhook_secret: SecretStr | None = None
    # El token de `@BotFather`. Sin él, el bot no puede responder.
    telegram_bot_token: SecretStr | None = None
    # Interruptor de la IA: apagado, ningún mensaje sale hacia un proveedor de LLM.
    ia_habilitada: bool = False
    # Proveedor de la IA. El modelo no tiene valor por defecto: Google los retira cada pocos meses.
    gemini_api_key: SecretStr | None = None
    gemini_model: str | None = None
    # Topes por chat: mensajes que llaman al LLM y `/vincular` con un código inválido.
    llm_maximo_por_minuto: PositiveInt = 10
    llm_maximo_por_dia: PositiveInt = 100
    vincular_fallos_maximos: PositiveInt = 5
    vincular_ventana_minutos: PositiveInt = 10

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _separar_origenes(cls, valor: object) -> object:
        if isinstance(valor, str):
            return [origen.strip() for origen in valor.split(",") if origen.strip()]
        return valor


@lru_cache
def get_settings() -> Settings:
    return Settings()


Ajustes = Annotated[Settings, Depends(get_settings)]
