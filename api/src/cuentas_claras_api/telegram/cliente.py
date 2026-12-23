"""Lo que el bot necesita para responder en Telegram, sin atarse a un cliente HTTP concreto."""

import logging
from typing import Annotated, Protocol

from fastapi import Depends

logger = logging.getLogger(__name__)


class ClienteTelegram(Protocol):
    """Envío de mensajes a un chat. Los tests lo sustituyen por un doble."""

    def enviar_mensaje(self, chat_id: int, texto: str) -> None: ...


class ClienteSinConfigurar:
    """Mientras no haya un cliente real: descarta la respuesta y lo deja en el log."""

    def enviar_mensaje(self, chat_id: int, texto: str) -> None:
        logger.warning("Sin cliente de Telegram configurado: la respuesta no se envía")


def get_cliente_telegram() -> ClienteTelegram:
    return ClienteSinConfigurar()


Telegram = Annotated[ClienteTelegram, Depends(get_cliente_telegram)]
