"""Lo que la app le manda a la API sobre los `Bolsillo`s: JSON validado con Pydantic."""

from datetime import date
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from cuentas_claras_api.comun.peticiones import ColorElegido, Monto
from cuentas_claras_api.comun.tablas import COLOR_POR_DEFECTO

Nombre = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]

# La fecha la dice el cliente: «hoy» es el del reloj del usuario, no el del servidor (en UTC).
# El rango evita pasarse de la última fecha que existe al abrir el `Ciclo` siguiente.
Fecha = Annotated[date, Field(ge=date(2000, 1, 1), le=date(2100, 12, 31))]


class BolsilloNuevo(BaseModel):
    nombre: Nombre
    categoria_id: UUID
    color: ColorElegido = COLOR_POR_DEFECTO
    cuenta_ids: list[UUID] = []
    recarga_inicial: Monto | None = None
    fecha_inicio: Fecha = Field(default_factory=date.today)


class BolsilloEditado(BaseModel):
    # La `Categoría` no es editable: mandarla es un error.
    model_config = ConfigDict(extra="forbid")

    nombre: Nombre | None = None
    color: ColorElegido | None = None
    cuenta_ids: list[UUID] | None = None

    @field_validator("nombre", "color", "cuenta_ids", mode="after")
    @classmethod
    def _sin_nulos(cls, valor: object) -> object:
        if valor is None:
            raise ValueError("No puede ser nulo")
        return valor


class RecargaNueva(BaseModel):
    monto: Monto
    fecha: Fecha = Field(default_factory=date.today)


class CierreDeCiclo(BaseModel):
    fecha_cierre: Fecha = Field(default_factory=date.today)
    arrastrar: bool = False
