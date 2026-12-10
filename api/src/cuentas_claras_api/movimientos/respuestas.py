"""Lo que la API le devuelve a la app sobre los `Movimiento`s, en JSON."""

from datetime import date
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from cuentas_claras_api.categorias.tablas import TipoDeCategoria


class MovimientoLeido(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    cuenta_id: UUID
    categoria_id: UUID
    tipo: TipoDeCategoria
    monto: Decimal
    fecha: date
    descripcion: str
    bolsillo_id: UUID | None
    recarga_bolsillo_id: UUID | None
