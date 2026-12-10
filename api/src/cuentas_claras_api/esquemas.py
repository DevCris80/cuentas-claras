"""Tipos de campo que comparten los cuerpos de `Movimiento` y `Transferencia`."""

from decimal import Decimal
from typing import Annotated

from pydantic import Field, StringConstraints

# Montos en COP, con el mismo tamaño que la columna `Numeric(14, 2)`. Siempre positivos:
# en una `Transferencia` el sentido lo dan la `Cuenta` origen y la destino, no el signo.
Monto = Annotated[Decimal, Field(gt=0, max_digits=14, decimal_places=2)]
Descripcion = Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)]
