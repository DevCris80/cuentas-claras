"""Cómo va un `Ciclo` de un `Bolsillo`. Funciones puras: reciben lo consultado, no consultan."""

from collections.abc import Iterable
from datetime import date
from decimal import Decimal

from cuentas_claras_api.bolsillos.respuestas import CicloLeido, EstadoDeCiclo

CERO = Decimal("0.00")


def ciclo(
    inicio: date,
    cierre: date | None,
    arrastre: Decimal,
    recargas: Iterable[Decimal],
    gastos: Iterable[tuple[date, Decimal]],
) -> CicloLeido:
    """Cupo, consumido y disponible: `cerca` desde el 80 % del cupo, `agotado` desde el 100 %.

    `gastos` son los (fecha, monto) vinculados al `Bolsillo`, de cualquier `Ciclo`: solo
    consumen los que caen entre `inicio` y `cierre` (sin tope si el `Ciclo` sigue abierto).
    """
    recargado = sum(recargas, CERO)
    cupo = arrastre + recargado
    consumido = sum(
        (
            monto
            for fecha, monto in gastos
            if inicio <= fecha and (cierre is None or fecha <= cierre)
        ),
        CERO,
    )
    # Sin cupo (o debiendo) no queda nada que gastar: cuenta como agotado.
    porcentaje = int(consumido * 100 // cupo) if cupo > 0 else 100
    if porcentaje >= 100:
        estado = EstadoDeCiclo.AGOTADO
    elif porcentaje >= 80:
        estado = EstadoDeCiclo.CERCA
    else:
        estado = EstadoDeCiclo.BIEN
    return CicloLeido(
        fecha_inicio=inicio,
        fecha_cierre=cierre,
        arrastre=arrastre,
        recargado=recargado,
        cupo=cupo,
        consumido=consumido,
        disponible=cupo - consumido,
        porcentaje=porcentaje,
        estado=estado,
    )
