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


def formatear_cop(monto: Decimal) -> str:
    """Formatea un monto en COP: `$ 200.000`, o `$ 200.000,50` solo cuando tiene centavos."""
    cuantizado = monto.quantize(Decimal("0.01"))
    entero, decimales = f"{cuantizado:,.2f}".split(".")
    entero_con_puntos = entero.replace(",", ".")
    if decimales == "00":
        return f"$ {entero_con_puntos}"
    return f"$ {entero_con_puntos},{decimales}"


def mensaje_sobrepago_deuda(
    saldo_actual: Decimal,
    fecha_saldo_inicial: date,
    monto_nuevo: Decimal,
    fecha_nueva: date,
    aporte_anterior: Decimal = Decimal("0.00"),
) -> str | None:
    """Mensaje de error si el pago sobrepasa lo debido, o `None` si es válido.

    Un pago anterior a `fecha_saldo_inicial` no cambia el saldo y pasa. Si la deuda ya estaba
    sobrepagada (`saldo_actual > 0`), una edición que no aumenta el sobrepago también pasa.
    """
    if fecha_nueva < fecha_saldo_inicial:
        return None
    saldo_sin_este = saldo_actual - aporte_anterior
    saldo_nuevo = saldo_sin_este + monto_nuevo
    limite = max(Decimal("0.00"), saldo_actual)
    if saldo_nuevo <= limite:
        return None
    if saldo_sin_este < 0:
        return f"Solo debes {formatear_cop(-saldo_sin_este)}"
    return "Esta deuda ya está al día"
