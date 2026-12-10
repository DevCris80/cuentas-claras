"""Tipos de campo que comparten varias respuestas."""

from cuentas_claras_api.comun.tablas import Color

# Al leer. Nombrar `Color` aquí lo publica en el OpenAPI: el frontend tiene que cubrirlos todos.
ColorLeido = Color | str
