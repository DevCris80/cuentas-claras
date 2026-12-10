"""Tipos de campo que comparten varios cuerpos de la API."""

from decimal import Decimal
from typing import Annotated

from pydantic import Field, StringConstraints

from cuentas_claras_api.modelos import Color

# Montos en COP, con el mismo tamaño que la columna `Numeric(14, 2)`. Siempre positivos:
# en una `Transferencia` el sentido lo dan la `Cuenta` origen y la destino, no el signo.
Monto = Annotated[Decimal, Field(gt=0, max_digits=14, decimal_places=2)]
Descripcion = Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)]
# El nombre de un color de la paleta, o uno propio del usuario en hex (`#a1b2c3`).
ColorElegido = Annotated[str, StringConstraints(pattern=f"^({'|'.join(Color)}|#[0-9a-f]{{6}})$")]
# Al leer. Nombrar `Color` aquí lo publica en el OpenAPI: el frontend tiene que cubrirlos todos.
ColorLeido = Color | str
