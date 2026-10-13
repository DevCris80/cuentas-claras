"""El saldo de una `Cuenta` y los `Renglón`es que lo explican.

Es el único lugar que sabe qué cambia un saldo, con qué signo y desde qué fecha. El saldo
nunca se guarda en una columna: se calcula al consultar.
"""

from collections.abc import Iterable
from datetime import date
from decimal import Decimal
from typing import Literal
from uuid import UUID

import sqlalchemy as sa
from pydantic import BaseModel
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


def renglones_de(sesion: Session, cuenta: Cuenta) -> list[Renglon]:
    """Los `Movimiento`s y `Transferencia`s de una `Cuenta`, mezclados, del más nuevo al más viejo.

    Es el detalle de `calcular_saldos`: el `Saldo inicial` más los renglones que afectan el
    saldo da el saldo de la `Cuenta`.
    """
    movimientos = sesion.scalars(sa.select(Movimiento).where(Movimiento.cuenta_id == cuenta.id))
    transferencias = sesion.scalars(
        sa.select(Transferencia).where(
            sa.or_(
                Transferencia.cuenta_origen_id == cuenta.id,
                Transferencia.cuenta_destino_id == cuenta.id,
            )
        )
    )
    renglones = [
        (
            m.fecha_creacion,
            Renglon(
                clase="movimiento",
                id=m.id,
                fecha=m.fecha,
                descripcion=m.descripcion,
                monto=m.monto if m.tipo == TipoDeCategoria.INGRESO else -m.monto,
                afecta_saldo=m.fecha >= cuenta.fecha_saldo_inicial,
                categoria_id=m.categoria_id,
                otra_cuenta_id=None,
            ),
        )
        for m in movimientos
    ] + [
        (
            t.fecha_creacion,
            Renglon(
                clase="transferencia",
                id=t.id,
                fecha=t.fecha,
                descripcion=t.descripcion,
                monto=t.monto if t.cuenta_destino_id == cuenta.id else -t.monto,
                afecta_saldo=t.fecha >= cuenta.fecha_saldo_inicial,
                categoria_id=None,
                otra_cuenta_id=(
                    t.cuenta_origen_id if t.cuenta_destino_id == cuenta.id else t.cuenta_destino_id
                ),
            ),
        )
        for t in transferencias
    ]
    renglones.sort(key=lambda par: (par[1].fecha, par[0], par[1].id), reverse=True)
    return [renglon for _, renglon in renglones]
