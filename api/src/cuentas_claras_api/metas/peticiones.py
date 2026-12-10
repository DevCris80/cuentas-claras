"""Lo que la app le manda a la API sobre las `MetaDeAhorro`s y sus `Abono`s, en JSON."""

from datetime import date
from decimal import Decimal
from typing import Annotated

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
)

from cuentas_claras_api.comun.peticiones import ColorElegido, Descripcion, Monto
from cuentas_claras_api.comun.tablas import COLOR_POR_DEFECTO

Nombre = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]


def _distinto_de_cero(valor: Decimal) -> Decimal:
    if valor == 0:
        raise ValueError("El monto no puede ser cero")
    return valor


def _exigir_no_nulo(valor: object) -> object:
    if valor is None:
        raise ValueError("No puede ser nulo")
    return valor


MontoDeAbono = Annotated[
    Decimal,
    Field(max_digits=14, decimal_places=2),
    AfterValidator(_distinto_de_cero),
]


class MetaNueva(BaseModel):
    nombre: Nombre
    monto_objetivo: Monto
    fecha_objetivo: date | None = None
    color: ColorElegido = COLOR_POR_DEFECTO


class MetaEditada(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nombre: Nombre | None = None
    monto_objetivo: Monto | None = None
    fecha_objetivo: date | None = None
    color: ColorElegido | None = None

    @field_validator("nombre", "monto_objetivo", "color", mode="after")
    @classmethod
    def _sin_nulos(cls, valor: object) -> object:
        return _exigir_no_nulo(valor)


class AbonoNuevo(BaseModel):
    monto: MontoDeAbono
    fecha: date
    nota: Descripcion = ""


class AbonoEditado(BaseModel):
    model_config = ConfigDict(extra="forbid")

    monto: MontoDeAbono | None = None
    fecha: date | None = None
    nota: Descripcion | None = None

    @field_validator("monto", "fecha", "nota", mode="after")
    @classmethod
    def _sin_nulos(cls, valor: object) -> object:
        return _exigir_no_nulo(valor)
