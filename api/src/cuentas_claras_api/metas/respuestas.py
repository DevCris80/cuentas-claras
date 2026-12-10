"""Lo que la API le devuelve a la app sobre las `MetaDeAhorro`s y sus `Abono`s, en JSON."""

from datetime import date
from decimal import Decimal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
)

from cuentas_claras_api.comun.respuestas import ColorLeido


class AbonoLeido(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    monto: Decimal
    fecha: date
    nota: str


class MetaLeida(BaseModel):
    id: UUID
    nombre: str
    monto_objetivo: Decimal | None
    fecha_objetivo: date | None
    color: ColorLeido
    avance: Decimal
    # Nulo sin monto objetivo.
    porcentaje: int | None


class MetaDetalle(MetaLeida):
    abonos: list[AbonoLeido]
