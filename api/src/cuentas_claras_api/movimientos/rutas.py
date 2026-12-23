from collections.abc import Sequence
from datetime import date
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select

from cuentas_claras_api.auth import UsuarioActual
from cuentas_claras_api.categorias.tablas import TipoDeCategoria
from cuentas_claras_api.db import Sesion
from cuentas_claras_api.movimientos.peticiones import MovimientoEditado, MovimientoNuevo
from cuentas_claras_api.movimientos.respuestas import MovimientoLeido
from cuentas_claras_api.movimientos.servicios import (
    crear_movimiento,
    modificar_movimiento,
    movimiento_del_usuario,
)
from cuentas_claras_api.movimientos.tablas import Movimiento

router = APIRouter(prefix="/movimientos", tags=["movimientos"])


@router.post("", status_code=status.HTTP_201_CREATED, response_model=MovimientoLeido)
def registrar_movimiento(
    datos: MovimientoNuevo, usuario: UsuarioActual, sesion: Sesion
) -> Movimiento:
    """Registra un `Movimiento` de ingreso o de gasto en una `Cuenta` del usuario.

    Si es un ingreso sobre una `Deuda`, 422 si supera lo que se debe (desde su fecha de corte).
    """
    return crear_movimiento(sesion, usuario, datos)


@router.get("", response_model=list[MovimientoLeido])
def listar_movimientos(
    usuario: UsuarioActual,
    sesion: Sesion,
    fecha_desde: date | None = None,
    fecha_hasta: date | None = None,
    tipo: TipoDeCategoria | None = None,
    categoria_id: Annotated[list[UUID] | None, Query()] = None,
    cuenta_id: UUID | None = None,
    limite: Annotated[int | None, Query(ge=1, le=500)] = None,
) -> Sequence[Movimiento]:
    """Los `Movimiento`s del usuario, del más reciente al más antiguo.

    Entre los de una misma fecha va primero el último que se registró. Los filtros se
    combinan: sin ninguno van todos; las dos fechas del rango entran en él, y repetir
    `categoria_id` trae los de cualquiera de esas `Categoría`s. Con `limite` solo
    vienen los primeros de esa lista (los más recientes). Filtrar por una
    `Cuenta` o `Categoría` que no existe, o de otro usuario, da una lista vacía.
    """
    if fecha_desde is not None and fecha_hasta is not None and fecha_desde > fecha_hasta:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "La fecha «desde» no puede ser posterior a la fecha «hasta»",
        )
    # Siempre acotada al usuario: ningún filtro puede traer Movimientos ajenos.
    consulta = select(Movimiento).where(Movimiento.usuario_id == usuario.id)
    if fecha_desde is not None:
        consulta = consulta.where(Movimiento.fecha >= fecha_desde)
    if fecha_hasta is not None:
        consulta = consulta.where(Movimiento.fecha <= fecha_hasta)
    if tipo is not None:
        consulta = consulta.where(Movimiento.tipo == tipo)
    if categoria_id:
        consulta = consulta.where(Movimiento.categoria_id.in_(categoria_id))
    if cuenta_id is not None:
        consulta = consulta.where(Movimiento.cuenta_id == cuenta_id)
    return sesion.scalars(
        consulta.order_by(
            Movimiento.fecha.desc(), Movimiento.fecha_creacion.desc(), Movimiento.id
        ).limit(limite)
    ).all()


@router.get("/{movimiento_id}", response_model=MovimientoLeido)
def leer_movimiento(movimiento_id: UUID, usuario: UsuarioActual, sesion: Sesion) -> Movimiento:
    """Un `Movimiento` del usuario."""
    return movimiento_del_usuario(sesion, usuario, movimiento_id)


@router.patch("/{movimiento_id}", response_model=MovimientoLeido)
def editar_movimiento(
    movimiento_id: UUID, datos: MovimientoEditado, usuario: UsuarioActual, sesion: Sesion
) -> Movimiento:
    """Cambia los campos enviados de un `Movimiento`; lo que no se envía no cambia.

    Si queda como ingreso sobre una `Deuda`, 422 si supera lo que se debe o aumenta un sobrepago.
    """
    return modificar_movimiento(sesion, usuario, movimiento_id, datos)


@router.delete("/{movimiento_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_movimiento(movimiento_id: UUID, usuario: UsuarioActual, sesion: Sesion) -> None:
    """Elimina un `Movimiento` del usuario."""
    sesion.delete(movimiento_del_usuario(sesion, usuario, movimiento_id))
    sesion.commit()
