"""Lo que la app le manda a la API sobre las `Cuenta`s: JSON validado con Pydantic."""

from datetime import date, datetime
from decimal import Decimal
from typing import Annotated
from zoneinfo import ZoneInfo

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
)

from cuentas_claras_api.comun.peticiones import ColorElegido
from cuentas_claras_api.comun.tablas import COLOR_POR_DEFECTO
from cuentas_claras_api.cuentas.tablas import TipoDeCuenta

Nombre = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]


# Montos en COP, con el mismo tamaño que la columna `Numeric(14, 2)`.
Dinero = Annotated[Decimal, Field(max_digits=14, decimal_places=2)]


def _hoy() -> date:
    """La fecha de hoy en Colombia, no la del reloj del servidor (que suele estar en UTC).

    De noche en Colombia ya es mañana en UTC: una fecha de corte un día adelantada dejaría
    fuera del saldo los `Movimiento`s de hoy.
    """
    return datetime.now(ZoneInfo("America/Bogota")).date()


class CuentaNueva(BaseModel):
    nombre: Nombre
    tipo: TipoDeCuenta
    saldo_inicial: Dinero = Decimal(0)
    fecha_saldo_inicial: date = Field(default_factory=_hoy)
    color: ColorElegido = COLOR_POR_DEFECTO


class CuentaEditada(BaseModel):
    # El `tipo` no se edita: mandarlo (o cualquier otro campo) es un error, no se ignora.
    model_config = ConfigDict(extra="forbid")

    nombre: Nombre | None = None
    saldo_inicial: Dinero | None = None
    fecha_saldo_inicial: date | None = None
    color: ColorElegido | None = None
