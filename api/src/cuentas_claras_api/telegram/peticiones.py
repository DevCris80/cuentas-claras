"""Lo que Telegram le manda al webhook: solo los campos que el bot usa.

Todo lo que puede faltar es opcional: un 422 haría que Telegram reenvíe el mismo update.
"""

from pydantic import BaseModel, Field


class ChatDeTelegram(BaseModel):
    id: int
    type: str


class RemitenteDeTelegram(BaseModel):
    id: int


class MensajeDeTelegram(BaseModel):
    chat: ChatDeTelegram
    remitente: RemitenteDeTelegram | None = Field(default=None, alias="from")
    text: str | None = None


class ActualizacionRecibida(BaseModel):
    update_id: int
    message: MensajeDeTelegram | None = None
