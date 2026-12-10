"""Lo que la API le devuelve a la app sobre los datos propios de una `Deuda`, en JSON."""

from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from cuentas_claras_api.deudas.tablas import TipoDeDeuda


class CorteLeido(BaseModel):
    """El último corte de una tarjeta de crédito."""

    fecha: date
    a_pagar: Decimal
    cuota_de_manejo_pendiente: bool


class DeudaLeida(BaseModel):
    """Los datos de una `Deuda` que acompañan a su `Cuenta`; el saldo va en la `Cuenta`."""

    model_config = ConfigDict(from_attributes=True)

    tipo_deuda: TipoDeDeuda
    tasa_ea: Decimal | None
    cuota: Decimal | None
    dia_de_pago: int | None
    dia_de_corte: int | None
    cuota_de_manejo: Decimal | None


class DeudaConVencimientos(DeudaLeida):
    """Suma lo que depende del día en que se consulta; solo lo devuelve `/deudas`."""

    corte: CorteLeido | None = None
    # La fecha de pago, si cae en los próximos 3 días y hay algo que pagar.
    pago_proximo: date | None = None
