"""Lo que la API le devuelve a la app sobre los reportes, en JSON."""

from datetime import date
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel

from cuentas_claras_api.categorias.tablas import Icono
from cuentas_claras_api.comun.respuestas import ColorLeido


class TotalDeCategoria(BaseModel):
    """Lo que suman los `Movimiento`s de una `Categoría` en el período."""

    categoria_id: UUID
    nombre: str
    # Los de la `Categoría`, para que la gráfica la pinte igual que en el resto de la app.
    color: ColorLeido
    icono: Icono
    total: Decimal


class Resumen(BaseModel):
    desde: date
    hasta: date
    total_ingresos: Decimal
    total_gastos: Decimal
    # Ingresos − gastos: negativo si el período cerró en rojo.
    balance: Decimal
    # Solo las `Categoría`s con `Movimiento`s en el período, de la que más suma a la que menos.
    gastos_por_categoria: list[TotalDeCategoria]
    ingresos_por_categoria: list[TotalDeCategoria]
