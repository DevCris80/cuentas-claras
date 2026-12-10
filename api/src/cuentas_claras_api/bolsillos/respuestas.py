"""Lo que la API le devuelve a la app sobre los `Bolsillo`s y sus `Ciclo`s, en JSON."""

from datetime import date
from decimal import Decimal
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel

from cuentas_claras_api.comun.respuestas import ColorLeido


class EstadoDeCiclo(StrEnum):
    BIEN = "bien"
    CERCA = "cerca"
    AGOTADO = "agotado"


class CicloLeido(BaseModel):
    fecha_inicio: date
    # Nula en el `Ciclo` actual.
    fecha_cierre: date | None
    # Lo que llegó del `Ciclo` anterior: negativo si fue un faltante.
    arrastre: Decimal
    recargado: Decimal
    cupo: Decimal
    consumido: Decimal
    disponible: Decimal
    # Entero hacia abajo: 79,9 % todavía no avisa.
    porcentaje: int
    estado: EstadoDeCiclo


class BolsilloLeido(BaseModel):
    id: UUID
    nombre: str
    categoria_id: UUID
    color: ColorLeido
    cuenta_ids: list[UUID]
    # El `Ciclo` actual.
    ciclo: CicloLeido


class RecargaLeida(BaseModel):
    id: UUID
    monto: Decimal
    fecha: date
    # El ingreso que la originó: entonces se revierte editándolo o eliminándolo.
    movimiento_id: UUID | None


class BolsilloDetalle(BolsilloLeido):
    # Las del `Ciclo` actual, de la más reciente a la más antigua.
    recargas: list[RecargaLeida]
    # Los `Ciclo`s cerrados, del más reciente al más antiguo.
    historial: list[CicloLeido]
