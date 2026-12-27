"""Los servicios externos del bot, según la configuración. Los tests los sustituyen."""

from typing import Annotated

from fastapi import Depends

from cuentas_claras_api.config import Ajustes
from cuentas_claras_api.telegram.cliente import ClienteSinConfigurar, ClienteTelegram
from cuentas_claras_api.telegram.cliente_http import ClienteTelegramHttp
from cuentas_claras_api.telegram.extraccion import ExtractorDeMovimiento, ExtractorSinConfigurar
from cuentas_claras_api.telegram.gemini import ExtractorGemini
from cuentas_claras_api.telegram.http import get_http


def get_cliente_telegram(ajustes: Ajustes) -> ClienteTelegram:
    if not ajustes.telegram_bot_token:
        return ClienteSinConfigurar()
    return ClienteTelegramHttp(ajustes.telegram_bot_token, get_http())


def get_extractor(ajustes: Ajustes) -> ExtractorDeMovimiento:
    if not ajustes.gemini_api_key or not ajustes.gemini_model:
        return ExtractorSinConfigurar()
    return ExtractorGemini(ajustes.gemini_api_key, ajustes.gemini_model, get_http())


Telegram = Annotated[ClienteTelegram, Depends(get_cliente_telegram)]
Extractor = Annotated[ExtractorDeMovimiento, Depends(get_extractor)]
