"""Lo que la app le manda a la API sobre las `Categoría`s: JSON validado con Pydantic."""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints

from cuentas_claras_api.categorias.tablas import ICONO_POR_DEFECTO, Icono, TipoDeCategoria
from cuentas_claras_api.comun.peticiones import ColorElegido
from cuentas_claras_api.comun.tablas import COLOR_POR_DEFECTO

Nombre = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)]


class CategoriaNueva(BaseModel):
    nombre: Nombre
    tipo: TipoDeCategoria
    color: ColorElegido = COLOR_POR_DEFECTO
    icono: Icono = ICONO_POR_DEFECTO


class CategoriaEditada(BaseModel):
    # El tipo no es editable: mandarlo es un error, no un campo que se ignora en silencio.
    model_config = ConfigDict(extra="forbid")

    nombre: Nombre | None = None
    color: ColorElegido | None = None
    icono: Icono | None = None
