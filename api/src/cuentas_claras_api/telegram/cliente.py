"""Lo que el bot necesita para responder en Telegram, sin atarse a un cliente HTTP concreto."""

import logging
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Annotated, Protocol

from fastapi import Depends

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Boton:
    texto: str
    datos: str


@dataclass(frozen=True)
class Respuesta:
    """Un mensaje del bot, con sus filas de botones."""

    texto: str
    botones: Sequence[Sequence[Boton]] = ()


class ClienteTelegram(Protocol):
    """Envío de mensajes a un chat. Los tests lo sustituyen por un doble."""

    def enviar_mensaje(
        self, chat_id: int, texto: str, botones: Sequence[Sequence[Boton]] = ()
    ) -> None: ...

    def responder_callback(self, callback_id: str) -> None:
        """Cierra el indicador de carga del botón pulsado."""
        ...


class ClienteSinConfigurar:
    """Mientras no haya un cliente real: descarta la respuesta y lo deja en el log."""

    def enviar_mensaje(
        self, chat_id: int, texto: str, botones: Sequence[Sequence[Boton]] = ()
    ) -> None:
        logger.warning("Sin cliente de Telegram configurado: la respuesta no se envía")

    def responder_callback(self, callback_id: str) -> None:
        pass


def get_cliente_telegram() -> ClienteTelegram:
    return ClienteSinConfigurar()


Telegram = Annotated[ClienteTelegram, Depends(get_cliente_telegram)]
