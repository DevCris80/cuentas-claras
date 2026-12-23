"""Lo que la API le devuelve a la app sobre el vínculo con Telegram, en JSON."""

from datetime import datetime

from pydantic import BaseModel


class CodigoVinculacionCreado(BaseModel):
    # Se entrega solo aquí: después solo queda su hash.
    codigo: str
    expira_en: datetime
