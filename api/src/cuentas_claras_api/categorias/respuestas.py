"""Lo que la API le devuelve a la app sobre las `Categoría`s, en JSON."""

from uuid import UUID

from pydantic import BaseModel, ConfigDict

from cuentas_claras_api.categorias.tablas import Icono, TipoDeCategoria
from cuentas_claras_api.comun.respuestas import ColorLeido


class CategoriaLeida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    nombre: str
    tipo: TipoDeCategoria
    color: ColorLeido
    icono: Icono
