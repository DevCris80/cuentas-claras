"""Lo que la app le manda a la API sobre las `Deuda`s, en JSON validado con Pydantic."""

from datetime import date, datetime
from decimal import Decimal
from typing import Annotated
from zoneinfo import ZoneInfo

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
)

from cuentas_claras_api.comun.peticiones import ColorElegido
from cuentas_claras_api.comun.tablas import COLOR_POR_DEFECTO
from cuentas_claras_api.deudas.tablas import TipoDeDeuda

Nombre = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]

# Montos en COP, con el mismo tamaño que la columna `Numeric(14, 2)`.
Dinero = Annotated[Decimal, Field(max_digits=14, decimal_places=2)]
MontoPositivo = Annotated[Decimal, Field(gt=0, max_digits=14, decimal_places=2)]
# Tasa efectiva anual como fracción (0.245 = 24,5 %).
Tasa = Annotated[Decimal, Field(ge=0, max_digits=8, decimal_places=6)]
Dia = Annotated[int, Field(ge=1, le=31)]


def hoy_en_colombia() -> date:
    """La fecha de hoy en Colombia, no la del reloj del servidor (que suele estar en UTC)."""
    return datetime.now(ZoneInfo("America/Bogota")).date()


def _exigir_no_nulo(valor: object) -> object:
    if valor is None:
        raise ValueError("No puede ser nulo")
    return valor


class DeudaNueva(BaseModel):
    nombre: Nombre
    tipo_deuda: TipoDeDeuda
    saldo_inicial: Dinero = Decimal(0)
    fecha_saldo_inicial: date = Field(default_factory=hoy_en_colombia)
    color: ColorElegido = COLOR_POR_DEFECTO
    tasa_ea: Tasa | None = None
    cuota: MontoPositivo | None = None
    dia_de_pago: Dia | None = None
    # Solo en tarjeta de crédito.
    dia_de_corte: Dia | None = None
    cuota_de_manejo: MontoPositivo | None = None


class DeudaEditada(BaseModel):
    # El `tipo` de `Cuenta` no se edita: mandarlo (o cualquier otro campo) es un error.
    model_config = ConfigDict(extra="forbid")

    nombre: Nombre | None = None
    tipo_deuda: TipoDeDeuda | None = None
    saldo_inicial: Dinero | None = None
    fecha_saldo_inicial: date | None = None
    color: ColorElegido | None = None
    tasa_ea: Tasa | None = None
    cuota: MontoPositivo | None = None
    dia_de_pago: Dia | None = None
    dia_de_corte: Dia | None = None
    cuota_de_manejo: MontoPositivo | None = None

    @field_validator(
        "nombre", "tipo_deuda", "saldo_inicial", "fecha_saldo_inicial", "color", mode="after"
    )
    @classmethod
    def _sin_nulos(cls, valor: object) -> object:
        return _exigir_no_nulo(valor)
