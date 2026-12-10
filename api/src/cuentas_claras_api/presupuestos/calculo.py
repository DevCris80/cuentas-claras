"""Cómo va un `Presupuesto` cada mes. Funciones puras: reciben lo consultado, no consultan."""

from collections.abc import Mapping, Sequence
from datetime import date, timedelta
from decimal import Decimal

from cuentas_claras_api.presupuestos.respuestas import (
    Estado,
    MesDePresupuesto,
)


def comparar(mes: date, limite: Decimal, gastado: Decimal) -> MesDePresupuesto:
    """Lo gastado en `mes` frente a su límite: `cerca` desde el 80 %, `excedido` desde el 100 %."""
    if gastado >= limite:
        estado = Estado.EXCEDIDO
    elif gastado * 100 >= limite * 80:
        estado = Estado.CERCA
    else:
        estado = Estado.BIEN
    return MesDePresupuesto(
        mes=mes,
        limite=limite,
        gastado=gastado,
        porcentaje=int(gastado * 100 // limite),
        estado=estado,
    )


def meses(
    limites: Sequence[tuple[date, Decimal]], gastos: Mapping[date, Decimal], hasta: date
) -> list[MesDePresupuesto]:
    """Cada mes desde el primer límite hasta `hasta`, del más antiguo al más reciente.

    `limites` va del mes más antiguo al más reciente, cada uno como su día 1; cada límite
    rige desde su mes hasta el siguiente. `gastos` trae lo gastado por mes (día 1); un mes
    que no aparece no tuvo gastos. Vacía si `hasta` es anterior al primer límite.
    """
    resultado = []
    mes = limites[0][0]
    while mes <= hasta:
        limite = next(monto for desde, monto in reversed(limites) if desde <= mes)
        resultado.append(comparar(mes, limite, gastos.get(mes, Decimal("0.00"))))
        mes = (mes + timedelta(days=31)).replace(day=1)
    return resultado
