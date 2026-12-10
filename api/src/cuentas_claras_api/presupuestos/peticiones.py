"""Lo que la app le manda a la API sobre los `Presupuesto`s: JSON validado con Pydantic."""

from datetime import date
from typing import Annotated
from uuid import UUID

from pydantic import AfterValidator, BaseModel, ConfigDict, Field

from cuentas_claras_api.comun.peticiones import Monto

# Un mes se manda como cualquiera de sus días y se guarda como el día 1. Lo dice el cliente:
# el «mes en curso» es el del reloj del usuario, no el del servidor (en UTC).
# El rango evita recorrer miles de meses o pasarse de la última fecha que existe.
Mes = Annotated[
    date,
    Field(ge=date(2000, 1, 1), le=date(2100, 12, 31)),
    AfterValidator(lambda fecha: fecha.replace(day=1)),
]


class PresupuestoNuevo(BaseModel):
    categoria_id: UUID
    limite: Monto
    mes: Mes


class PresupuestoEditado(BaseModel):
    # La `Categoría` no es editable: mandarla es un error.
    model_config = ConfigDict(extra="forbid")

    limite: Monto
    mes: Mes
