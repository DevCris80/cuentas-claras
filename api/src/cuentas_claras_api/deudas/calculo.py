"""Fechas de corte y pago de una `Deuda`. Funciones puras: reciben lo consultado, no consultan."""

from calendar import monthrange
from datetime import date
from decimal import Decimal


def _dia_del_mes(anio: int, mes: int, dia: int) -> date:
    """El `dia` de ese mes, o su último día si el mes no llega. `mes` puede ser 0 o 13."""
    anio, mes = anio + (mes - 1) // 12, (mes - 1) % 12 + 1
    return date(anio, mes, min(dia, monthrange(anio, mes)[1]))


def ultimo_corte(dia: int, hoy: date) -> date:
    """La fecha de corte más reciente, contando la de hoy."""
    este_mes = _dia_del_mes(hoy.year, hoy.month, dia)
    return este_mes if este_mes <= hoy else _dia_del_mes(hoy.year, hoy.month - 1, dia)


def proximo_dia(dia: int, hoy: date) -> date:
    """La siguiente fecha que cae en `dia`, contando la de hoy."""
    este_mes = _dia_del_mes(hoy.year, hoy.month, dia)
    return este_mes if este_mes >= hoy else _dia_del_mes(hoy.year, hoy.month + 1, dia)


def a_pagar(saldo_al_corte: Decimal, pagado_desde_el_corte: Decimal) -> Decimal:
    """Lo que se debía al corte (saldo negativo) menos lo pagado después; nunca menos de cero."""
    return max(Decimal("0.00"), -saldo_al_corte - pagado_desde_el_corte)
