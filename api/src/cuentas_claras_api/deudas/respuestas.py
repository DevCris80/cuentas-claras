"""Lo que la API le devuelve a la app sobre los datos propios de una `Deuda`, en JSON."""

from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from cuentas_claras_api.deudas.tablas import TipoDeDeuda


class DeudaLeida(BaseModel):
    """Los datos de una `Deuda` que acompañan a su `Cuenta`; el saldo va en la `Cuenta`."""

    model_config = ConfigDict(from_attributes=True)

    tipo_deuda: TipoDeDeuda
    tasa_ea: Decimal | None
    cuota: Decimal | None
    dia_de_pago: int | None
    dia_de_corte: int | None
    cuota_de_manejo: Decimal | None
