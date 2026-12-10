"""Lo que comparten las tablas de varias funcionalidades."""

from enum import StrEnum

import sqlalchemy as sa


class Color(StrEnum):
    """Paleta base de `Categoría`s, `Cuenta`s, `Meta de ahorro`s y `Bolsillo`s (`docs/diseno.md`).

    Son nombres, no hex: el tono de cada uno en claro y en oscuro vive en `web/src/index.css`.
    """

    PIZARRA = "pizarra"
    MALVA = "malva"
    SALVIA = "salvia"
    TERRACOTA = "terracota"
    OCRE = "ocre"
    LAVANDA = "lavanda"
    CIRUELA = "ciruela"
    MUSGO = "musgo"
    CIELO = "cielo"
    DURAZNO = "durazno"
    PETROLEO = "petroleo"
    GRAFITO = "grafito"


COLOR_POR_DEFECTO = Color.PIZARRA


def enum_como_texto(enum: type[StrEnum]) -> sa.Enum:
    """Un enum guardado como texto, no como enum nativo: sumarle valores no exige migrar."""
    return sa.Enum(
        enum, native_enum=False, length=20, values_callable=lambda e: [m.value for m in e]
    )
