"""Lo que Telegram le manda al webhook: solo los campos que el bot usa.

Todo lo que puede faltar es opcional: un 422 haría que Telegram reenvíe el mismo update.
"""

from typing import Annotated

from pydantic import AfterValidator, BaseModel, Field

from cuentas_claras_api.telegram.parsers import quitar_caracteres_invalidos


class ChatDeTelegram(BaseModel):
    id: int
    type: str


class RemitenteDeTelegram(BaseModel):
    id: int


class MensajeDeTelegram(BaseModel):
    chat: ChatDeTelegram
    remitente: RemitenteDeTelegram | None = Field(default=None, alias="from")
    text: Annotated[str, AfterValidator(quitar_caracteres_invalidos)] | None = None


class MensajeConBotones(BaseModel):
    chat: ChatDeTelegram


class PulsacionDeBoton(BaseModel):
    id: str
    remitente: RemitenteDeTelegram | None = Field(default=None, alias="from")
    message: MensajeConBotones | None = None
    data: str | None = None


class ActualizacionRecibida(BaseModel):
    update_id: int
    message: MensajeDeTelegram | None = None
    callback_query: PulsacionDeBoton | None = None

    def chat_privado(self) -> int | None:
        """El chat, solo si es el privado de quien escribe o pulsa.

        En un grupo cualquier miembro podría pulsar los botones de otro.
        """
        origen = self.message or self.callback_query
        if origen is None or origen.remitente is None:
            return None
        chat = origen.chat if isinstance(origen, MensajeDeTelegram) else None
        if isinstance(origen, PulsacionDeBoton) and origen.message is not None:
            chat = origen.message.chat
        if chat is None or chat.type != "private" or chat.id != origen.remitente.id:
            return None
        return chat.id
