"""Lo que la app le manda a la API sobre las `Transferencia`s: JSON validado con Pydantic."""

from datetime import date
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from cuentas_claras_api.comun.peticiones import Descripcion, Monto


class TransferenciaNueva(BaseModel):
    cuenta_origen_id: UUID
    cuenta_destino_id: UUID
    monto: Monto
    fecha: date
    descripcion: Descripcion = ""


class TransferenciaEditada(BaseModel):
    # Mandar un campo que no existe es un error, no algo que se ignora en silencio.
    model_config = ConfigDict(extra="forbid")

    cuenta_origen_id: UUID | None = None
    cuenta_destino_id: UUID | None = None
    monto: Monto | None = None
    fecha: date | None = None
    descripcion: Descripcion | None = None
