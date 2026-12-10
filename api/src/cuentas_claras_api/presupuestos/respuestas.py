"""Lo que la API le devuelve a la app sobre los `Presupuesto`s, en JSON."""

from datetime import date
from decimal import Decimal
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel


class Estado(StrEnum):
    BIEN = "bien"
    CERCA = "cerca"
    EXCEDIDO = "excedido"


class MesDePresupuesto(BaseModel):
    """Lo gastado en un mes frente al límite que regía en él."""

    mes: date
    limite: Decimal
    gastado: Decimal
    # Entero hacia abajo: 99,9 % se muestra como 99, no como un límite ya alcanzado.
    porcentaje: int
    estado: Estado


class PresupuestoLeido(MesDePresupuesto):
    id: UUID
    categoria_id: UUID


class PresupuestoDetalle(PresupuestoLeido):
    # Los meses anteriores a `mes` desde el primer límite, del más reciente al más antiguo.
    historial: list[MesDePresupuesto]
