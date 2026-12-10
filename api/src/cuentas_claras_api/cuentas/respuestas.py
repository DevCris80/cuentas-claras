"""Lo que la API le devuelve a la app sobre las `Cuenta`s, en JSON."""

from datetime import date
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import (
    BaseModel,
)

from cuentas_claras_api.comun.respuestas import ColorLeido
from cuentas_claras_api.cuentas.tablas import TipoDeCuenta
from cuentas_claras_api.deudas.respuestas import DeudaConVencimientos, DeudaLeida


class _DatosDeCuenta(BaseModel):
    id: UUID
    nombre: str
    tipo: TipoDeCuenta
    saldo_inicial: Decimal
    fecha_saldo_inicial: date
    color: ColorLeido
    saldo: Decimal


class CuentaConSaldo(_DatosDeCuenta):
    # Solo en una `Deuda`, con sus datos propios (tipo, tasa, cuota, días...).
    deuda: DeudaLeida | None = None


class CuentaDeDeuda(_DatosDeCuenta):
    deuda: DeudaConVencimientos


class Renglon(BaseModel):
    """Una línea del detalle de una `Cuenta`: un `Movimiento` o una `Transferencia`."""

    clase: Literal["movimiento", "transferencia"]
    id: UUID
    fecha: date
    descripcion: str
    # Con signo, visto desde esta `Cuenta`: positivo si entra plata, negativo si sale.
    monto: Decimal
    # Falso si es anterior a la fecha de corte: ya está reflejado en el `Saldo inicial`.
    afecta_saldo: bool
    # Solo en un `Movimiento`.
    categoria_id: UUID | None
    # Solo en una `Transferencia`: la `Cuenta` del otro lado.
    otra_cuenta_id: UUID | None
