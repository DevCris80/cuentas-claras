"""El dataset de las evaluaciones: mensajes inventados, sin datos financieros reales."""

from collections.abc import Sequence
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Literal, Self
from uuid import NAMESPACE_URL, uuid5

from pydantic import BaseModel, ConfigDict, Field, model_validator

from cuentas_claras_api.categorias.predefinidas import PREDEFINIDAS
from cuentas_claras_api.categorias.tablas import TipoDeCategoria
from cuentas_claras_api.cuentas.tablas import TipoDeCuenta
from cuentas_claras_api.telegram.extraccion import (
    CategoriaCatalogo,
    CuentaCatalogo,
    MotivoRechazo,
)

ARCHIVO = Path(__file__).with_name("casos.jsonl")

# Un jueves fijo: «ayer» o «el 10 de enero» significan lo mismo en todas las corridas.
HOY = date(2026, 1, 15)

type Idioma = Literal["es-CO", "en"]

CUENTAS = [
    CuentaCatalogo(id=uuid5(NAMESPACE_URL, nombre), nombre=nombre, tipo=tipo)
    for nombre, tipo in (
        ("Lulo Bank", TipoDeCuenta.DIGITAL),
        ("Nequi", TipoDeCuenta.DIGITAL),
        ("Efectivo", TipoDeCuenta.EFECTIVO),
        ("Tarjeta Nu", TipoDeCuenta.DEUDA),
    )
]
CATEGORIAS = [
    CategoriaCatalogo(id=uuid5(NAMESPACE_URL, nombre), nombre=nombre, tipo=tipo)
    for nombre, tipo, _, _ in PREDEFINIDAS
]


class PropuestaEsperada(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tipo: TipoDeCategoria
    monto: Decimal = Field(gt=0)
    # `None`: el mensaje no la dice y el bot debe preguntarla, no adivinarla.
    cuenta: str | None
    categoria: str | None
    fecha: date
    # Basta con que la descripción contenga una; vacía, cualquiera sirve.
    descripcion: list[str]


class Caso(BaseModel):
    """Un mensaje y lo que debe salir de él: una propuesta o un rechazo."""

    model_config = ConfigDict(extra="forbid")

    id: str
    idioma: Idioma
    mensaje: str = Field(min_length=1, max_length=500)
    propuesta: PropuestaEsperada | None = None
    # Los motivos que se aceptan: algunos mensajes admiten más de uno.
    rechazo: list[MotivoRechazo] | None = Field(default=None, min_length=1)

    @model_validator(mode="after")
    def _uno_de_los_dos(self) -> Self:
        if (self.propuesta is None) == (self.rechazo is None):
            raise ValueError("Un caso espera una propuesta o un rechazo, no ambos")
        return self


def cargar_casos() -> list[Caso]:
    lineas = ARCHIVO.read_text(encoding="utf-8").splitlines()
    return [Caso.model_validate_json(linea) for linea in lineas]


def elegir_casos(
    casos: Sequence[Caso], *, idioma: Idioma | None = None, limite: int | None = None
) -> list[Caso]:
    """Los del idioma y, con `limite`, una muestra repartida por todo el dataset."""
    elegidos = [c for c in casos if idioma is None or c.idioma == idioma]
    if limite is None or limite >= len(elegidos):
        return elegidos
    return [elegidos[i * len(elegidos) // limite] for i in range(limite)]
