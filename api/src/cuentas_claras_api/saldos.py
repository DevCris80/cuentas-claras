"""El saldo de una `Cuenta`. Es el único lugar donde se calcula: nunca se guarda en una columna."""

from collections.abc import Iterable
from decimal import Decimal
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.orm import Session

from cuentas_claras_api.modelos import Cuenta, Movimiento, TipoDeCategoria, Transferencia


def calcular_saldos(sesion: Session, cuentas: Iterable[Cuenta]) -> dict[UUID, Decimal]:
    """El saldo actual de cada `Cuenta`, por su id.

    Es `Saldo inicial` + ingresos − gastos + Transferencias recibidas − Transferencias
    enviadas, contando solo los de fecha igual o posterior a `fecha_saldo_inicial`: lo
    anterior ya está reflejado en el `Saldo inicial`.
    """
    cuentas = list(cuentas)
    saldos = {cuenta.id: cuenta.saldo_inicial for cuenta in cuentas}
    for neto in (_neto_de_movimientos(sesion, cuentas), _neto_de_transferencias(sesion, cuentas)):
        for cuenta_id, monto in neto.items():
            saldos[cuenta_id] += monto
    return saldos


def _neto_de_movimientos(sesion: Session, cuentas: list[Cuenta]) -> dict[UUID, Decimal]:
    """Ingresos − gastos de cada `Cuenta` desde su fecha de corte, en una sola consulta.

    Las `Cuenta`s sin `Movimiento`s que cuenten no aparecen en el resultado.
    """
    if not cuentas:
        return {}
    con_signo = sa.case(
        (Movimiento.tipo == TipoDeCategoria.INGRESO, Movimiento.monto), else_=-Movimiento.monto
    )
    filas = sesion.execute(
        sa.select(Movimiento.cuenta_id, sa.func.sum(con_signo))
        .join(Cuenta, Cuenta.id == Movimiento.cuenta_id)
        .where(
            Movimiento.cuenta_id.in_([cuenta.id for cuenta in cuentas]),
            Movimiento.fecha >= Cuenta.fecha_saldo_inicial,
        )
        .group_by(Movimiento.cuenta_id)
    )
    return {cuenta_id: neto for cuenta_id, neto in filas}


def _neto_de_transferencias(sesion: Session, cuentas: list[Cuenta]) -> dict[UUID, Decimal]:
    """Transferencias recibidas − enviadas de cada `Cuenta`, por su id.

    Cada lado se compara con la fecha de corte de SU `Cuenta`: una misma `Transferencia`
    puede contar para la `Cuenta` destino y no para la de origen, o al revés.
    """
    neto = {cuenta.id: Decimal(0) for cuenta in cuentas}
    if not neto:
        return neto
    lados = [(Transferencia.cuenta_destino_id, 1), (Transferencia.cuenta_origen_id, -1)]
    for cuenta_del_lado, signo in lados:
        totales = sesion.execute(
            sa.select(Cuenta.id, sa.func.sum(Transferencia.monto))
            .join(Transferencia, cuenta_del_lado == Cuenta.id)
            .where(Cuenta.id.in_(neto), Transferencia.fecha >= Cuenta.fecha_saldo_inicial)
            .group_by(Cuenta.id)
        )
        for cuenta_id, total in totales:
            neto[cuenta_id] += signo * total
    return neto
