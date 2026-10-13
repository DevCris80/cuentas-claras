"""El saldo de una `Cuenta`. Es el único lugar donde se calcula: nunca se guarda en una columna."""

from collections.abc import Iterable
from decimal import Decimal
from uuid import UUID

from sqlalchemy.orm import Session

from cuentas_claras_api.modelos import Cuenta


def calcular_saldos(sesion: Session, cuentas: Iterable[Cuenta]) -> dict[UUID, Decimal]:
    """El saldo actual de cada `Cuenta`, por su id.

    Parte del `Saldo inicial`. Las rebanadas de Movimientos y Transferencias suman aquí
    ingresos − gastos + Transferencias recibidas − Transferencias enviadas, contando solo
    los de fecha igual o posterior a `fecha_saldo_inicial` (para eso reciben la `sesion`).
    """
    return {cuenta.id: cuenta.saldo_inicial for cuenta in cuentas}
