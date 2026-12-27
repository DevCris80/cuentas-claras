"""Formato colombiano de lo que el bot le muestra al usuario."""

from datetime import date
from decimal import Decimal


def formatear_monto(monto: Decimal) -> str:
    """`$ 1.500.000` o, con centavos, `$ 1.500.000,50`."""
    decimales = 0 if monto == monto.to_integral_value() else 2
    # Python escribe 1,500,000.50: se intercambian los dos separadores.
    return "$ " + f"{monto:,.{decimales}f}".translate(str.maketrans(",.", ".,"))


def formatear_fecha(fecha: date) -> str:
    return f"{fecha:%d/%m/%Y}"
