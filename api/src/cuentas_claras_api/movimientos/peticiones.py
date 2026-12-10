"""Lo que la app le manda a la API sobre los `Movimiento`s: JSON validado con Pydantic."""

from datetime import date
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from cuentas_claras_api.categorias.tablas import TipoDeCategoria
from cuentas_claras_api.comun.peticiones import Descripcion, Monto


class MovimientoNuevo(BaseModel):
    cuenta_id: UUID
    categoria_id: UUID
    tipo: TipoDeCategoria
    monto: Monto
    fecha: date
    descripcion: Descripcion = ""
    bolsillo_id: UUID | None = None
    # Solo en un ingreso: el `Bolsillo` que se recarga con su monto y fecha.
    recarga_bolsillo_id: UUID | None = None
    # Solo en un gasto de una tarjeta: la fecha del corte cuya cuota de manejo es este gasto.
    cuota_de_manejo_del_corte: date | None = None


class MovimientoEditado(BaseModel):
    # Un campo que no se puede editar es un error, no algo que se ignora en silencio.
    model_config = ConfigDict(extra="forbid")

    cuenta_id: UUID | None = None
    categoria_id: UUID | None = None
    tipo: TipoDeCategoria | None = None
    monto: Monto | None = None
    fecha: date | None = None
    descripcion: Descripcion | None = None
    # El único que se puede mandar nulo a propósito: quita el vínculo.
    bolsillo_id: UUID | None = None
