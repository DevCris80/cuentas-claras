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
    model_validator,
)

from cuentas_claras_api.comun.peticiones import ColorElegido, Descripcion, Monto, exigir_no_nulo
from cuentas_claras_api.comun.tablas import COLOR_POR_DEFECTO

FECHA_SIN_MONTO = "Una fecha objetivo necesita un monto objetivo"

Nombre = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]


def _distinto_de_cero(valor: Decimal) -> Decimal:
    if valor == 0:
        raise ValueError("El monto no puede ser cero")
    return valor


MontoDeAbono = Annotated[
    Decimal,
    Field(max_digits=14, decimal_places=2),
    AfterValidator(_distinto_de_cero),
]


class MetaNueva(BaseModel):
    nombre: Nombre
    monto_objetivo: Monto | None = None
    fecha_objetivo: date | None = None
    color: ColorElegido = COLOR_POR_DEFECTO
    # Lo que ya estaba ahorrado: entra como primer `Abono`, con fecha de hoy.
    ahorrado: Monto | None = None

    @model_validator(mode="after")
    def _fecha_con_monto(self) -> MetaNueva:
        if self.fecha_objetivo and self.monto_objetivo is None:
            raise ValueError(FECHA_SIN_MONTO)
        return self


class MetaEditada(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nombre: Nombre | None = None
    monto_objetivo: Monto | None = None
    fecha_objetivo: date | None = None
    color: ColorElegido | None = None

    _sin_nulos = field_validator("nombre", "color")(exigir_no_nulo)


class AbonoNuevo(BaseModel):
    monto: MontoDeAbono
    fecha: date
    nota: Descripcion = ""


class AbonoEditado(BaseModel):
    model_config = ConfigDict(extra="forbid")

    monto: MontoDeAbono | None = None
    fecha: date | None = None
    nota: Descripcion | None = None

    _sin_nulos = field_validator("monto", "fecha", "nota")(exigir_no_nulo)
