"""`ClienteTelegram` sobre la Bot API: https://core.telegram.org/bots/api"""

from collections.abc import Sequence
from typing import Any

import httpx2 as httpx
from pydantic import SecretStr

from cuentas_claras_api.telegram.cliente import Boton

TIMEOUT_SEGUNDOS = 5


class ErrorDeTelegram(Exception):
    """Un envío falló. Nunca lleva la URL, que contiene el token del bot."""


class ClienteTelegramHttp:
    def __init__(self, token: SecretStr, http: httpx.Client) -> None:
        self._token = token
        self._http = http

    def _llamar(self, metodo: str, cuerpo: dict[str, Any]) -> None:
        url = f"https://api.telegram.org/bot{self._token.get_secret_value()}/{metodo}"
        try:
            respuesta = self._http.post(url, json=cuerpo, timeout=TIMEOUT_SEGUNDOS)
        except httpx.HTTPError as error:
            raise ErrorDeTelegram(f"{metodo}: {type(error).__name__}") from None
        if not respuesta.is_success:
            raise ErrorDeTelegram(f"{metodo}: HTTP {respuesta.status_code}") from None

    def enviar_mensaje(
        self, chat_id: int, texto: str, botones: Sequence[Sequence[Boton]] = ()
    ) -> None:
        # Sin `parse_mode`: el texto va plano, y lo que escribió el usuario o el LLM no puede
        # inyectar formato ni romper el envío.
        cuerpo: dict[str, Any] = {
            "chat_id": chat_id,
            "text": texto,
            "link_preview_options": {"is_disabled": True},
        }
        if botones:
            cuerpo["reply_markup"] = {
                "inline_keyboard": [
                    [{"text": b.texto, "callback_data": b.datos} for b in fila] for fila in botones
                ]
            }
        self._llamar("sendMessage", cuerpo)

    def responder_callback(self, callback_id: str) -> None:
        self._llamar("answerCallbackQuery", {"callback_query_id": callback_id})
