from datetime import date
from decimal import Decimal
from uuid import UUID

import sqlalchemy as sa
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from cuentas_claras_api.auth import UsuarioActual
from cuentas_claras_api.db import Sesion
from cuentas_claras_api.esquemas import ColorLeido
from cuentas_claras_api.modelos import Categoria, Icono, Movimiento, TipoDeCategoria

router = APIRouter(prefix="/reportes", tags=["reportes"])

# Con sus dos decimales, como la columna `monto`: un período vacío suma "0.00", no "0".
CERO = Decimal("0.00")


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


@router.get("/resumen")
def resumir_periodo(desde: date, hasta: date, usuario: UsuarioActual, sesion: Sesion) -> Resumen:
    """Totales de ingresos y gastos de un período, y su desglose por `Categoría`.

    Cuenta cada `Movimiento` del usuario con fecha entre `desde` y `hasta`, ambos incluidos,
    también los anteriores a la fecha de corte de su `Cuenta`: no cambian el saldo, pero son
    historial que alimenta los reportes. Las `Transferencia`s nunca entran: mover plata entre
    `Cuenta`s propias no es ingreso ni gasto (ADR-0004).
    """
    if desde > hasta:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "El período no es válido: «desde» es posterior a «hasta»",
        )
    total = sa.func.sum(Movimiento.monto)
    filas = sesion.execute(
        sa.select(
            Categoria.id, Categoria.nombre, Categoria.color, Categoria.icono, Movimiento.tipo, total
        )
        .join(Categoria, Categoria.id == Movimiento.categoria_id)
        .where(
            Movimiento.usuario_id == usuario.id,
            Movimiento.fecha >= desde,
            Movimiento.fecha <= hasta,
        )
        .group_by(Categoria.id, Movimiento.tipo)
        .order_by(total.desc(), sa.func.lower(Categoria.nombre))
    )
    desglose: dict[TipoDeCategoria, list[TotalDeCategoria]] = {tipo: [] for tipo in TipoDeCategoria}
    for categoria_id, nombre, color, icono, tipo, suma in filas:
        desglose[tipo].append(
            TotalDeCategoria(
                categoria_id=categoria_id, nombre=nombre, color=color, icono=icono, total=suma
            )
        )
    ingresos = desglose[TipoDeCategoria.INGRESO]
    gastos = desglose[TipoDeCategoria.GASTO]
    # Sumar los totales de unas pocas `Categoría`s es exacto y ahorra una segunda consulta.
    total_ingresos = sum((fila.total for fila in ingresos), CERO)
    total_gastos = sum((fila.total for fila in gastos), CERO)
    return Resumen(
        desde=desde,
        hasta=hasta,
        total_ingresos=total_ingresos,
        total_gastos=total_gastos,
        balance=total_ingresos - total_gastos,
        gastos_por_categoria=gastos,
        ingresos_por_categoria=ingresos,
    )
