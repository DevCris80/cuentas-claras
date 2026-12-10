"""Tipos de campo que comparten varias peticiones."""

from decimal import Decimal
from typing import Annotated

from pydantic import Field, StringConstraints

from cuentas_claras_api.comun.tablas import Color


def exigir_no_nulo(valor: object) -> object:
    """Para campos que se pueden omitir al editar, pero no mandar en `null`."""
    if valor is None:
        raise ValueError("No puede ser nulo")
    return valor


# Montos en COP, con el mismo tamaño que la columna `Numeric(14, 2)`. Siempre positivos:
# en una `Transferencia` el sentido lo dan la `Cuenta` origen y la destino, no el signo.
Monto = Annotated[Decimal, Field(gt=0, max_digits=14, decimal_places=2)]


Descripcion = Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)]


# El nombre de un color de la paleta, o uno propio del usuario en hex (`#a1b2c3`).
ColorElegido = Annotated[str, StringConstraints(pattern=f"^({'|'.join(Color)}|#[0-9a-f]{{6}})$")]
