"""Lo que la API le devuelve a la app sobre las `Transferencia`s, en JSON."""

from datetime import date
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class TransferenciaLeida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    cuenta_origen_id: UUID
    cuenta_destino_id: UUID
    monto: Decimal
    fecha: date
    descripcion: str
