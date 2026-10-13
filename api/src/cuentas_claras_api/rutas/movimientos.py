from collections.abc import Sequence
from datetime import date
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from sqlalchemy import select
from sqlalchemy.orm import Session

from cuentas_claras_api.auth import Usuario, UsuarioActual
from cuentas_claras_api.db import Sesion
from cuentas_claras_api.modelos import Categoria, Cuenta, Movimiento, TipoDeCategoria

router = APIRouter(prefix="/movimientos", tags=["movimientos"])

# Montos en COP, con el mismo tamaño que la columna `Numeric(14, 2)`.
Monto = Annotated[Decimal, Field(gt=0, max_digits=14, decimal_places=2)]
Descripcion = Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)]


class MovimientoNuevo(BaseModel):
    cuenta_id: UUID
    categoria_id: UUID
    tipo: TipoDeCategoria
    monto: Monto
    fecha: date
    descripcion: Descripcion = ""


class MovimientoEditado(BaseModel):
    # Un campo que no se puede editar es un error, no algo que se ignora en silencio.
    model_config = ConfigDict(extra="forbid")

    cuenta_id: UUID | None = None
    categoria_id: UUID | None = None
    tipo: TipoDeCategoria | None = None
    monto: Monto | None = None
    fecha: date | None = None
    descripcion: Descripcion | None = None


class MovimientoLeido(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    cuenta_id: UUID
    categoria_id: UUID
    tipo: TipoDeCategoria
    monto: Decimal
    fecha: date
    descripcion: str


def _movimiento_del_usuario(sesion: Session, usuario: Usuario, movimiento_id: UUID) -> Movimiento:
    """El `Movimiento` pedido, o 404 si no existe o es de otro usuario."""
    movimiento = sesion.get(Movimiento, movimiento_id)
    if movimiento is None or movimiento.usuario_id != usuario.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "El movimiento no existe")
    return movimiento


def _validar(sesion: Session, usuario: Usuario, movimiento: Movimiento) -> None:
    """422 si la `Cuenta` o la `Categoría` no son del usuario, o si el tipo no es el de esta.

    Se llama al registrar y al editar, con los cambios ya aplicados al `Movimiento`. La
    `Cuenta` o `Categoría` de otro usuario es como si no existiera.
    """
    # Sin autoflush: al editar, estas lecturas no deben mandar a la base de datos un cambio
    # que todavía no se sabe si es válido.
    with sesion.no_autoflush:
        cuenta = sesion.get(Cuenta, movimiento.cuenta_id)
        categoria = sesion.get(Categoria, movimiento.categoria_id)
    if cuenta is None or cuenta.usuario_id != usuario.id:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "La cuenta del movimiento no existe"
        )
    if categoria is None or categoria.usuario_id != usuario.id:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "La categoría del movimiento no existe"
        )
    if categoria.tipo != movimiento.tipo:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            f"La categoría «{categoria.nombre}» es de {categoria.tipo}: "
            f"no sirve para un movimiento de {movimiento.tipo}",
        )


@router.post("", status_code=status.HTTP_201_CREATED, response_model=MovimientoLeido)
def registrar_movimiento(
    datos: MovimientoNuevo, usuario: UsuarioActual, sesion: Sesion
) -> Movimiento:
    """Registra un `Movimiento` de ingreso o de gasto en una `Cuenta` del usuario."""
    movimiento = Movimiento(usuario_id=usuario.id, **datos.model_dump())
    _validar(sesion, usuario, movimiento)
    sesion.add(movimiento)
    sesion.commit()
    return movimiento


@router.get("", response_model=list[MovimientoLeido])
def listar_movimientos(
    usuario: UsuarioActual,
    sesion: Sesion,
    fecha_desde: date | None = None,
    fecha_hasta: date | None = None,
    categoria_id: UUID | None = None,
    cuenta_id: UUID | None = None,
) -> Sequence[Movimiento]:
    """Los `Movimiento`s del usuario, del más reciente al más antiguo.

    Entre los de una misma fecha va primero el último que se registró. Los filtros se
    combinan: sin ninguno van todos; las dos fechas del rango entran en él. Filtrar por una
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
    if categoria_id is not None:
        consulta = consulta.where(Movimiento.categoria_id == categoria_id)
    if cuenta_id is not None:
        consulta = consulta.where(Movimiento.cuenta_id == cuenta_id)
    return sesion.scalars(
        consulta.order_by(Movimiento.fecha.desc(), Movimiento.fecha_creacion.desc(), Movimiento.id)
    ).all()


@router.get("/{movimiento_id}", response_model=MovimientoLeido)
def leer_movimiento(movimiento_id: UUID, usuario: UsuarioActual, sesion: Sesion) -> Movimiento:
    """Un `Movimiento` del usuario."""
    return _movimiento_del_usuario(sesion, usuario, movimiento_id)


@router.patch("/{movimiento_id}", response_model=MovimientoLeido)
def editar_movimiento(
    movimiento_id: UUID, datos: MovimientoEditado, usuario: UsuarioActual, sesion: Sesion
) -> Movimiento:
    """Cambia los campos enviados de un `Movimiento`; lo que no se envía no cambia."""
    movimiento = _movimiento_del_usuario(sesion, usuario, movimiento_id)
    for campo, valor in datos.model_dump(exclude_none=True).items():
        setattr(movimiento, campo, valor)
    _validar(sesion, usuario, movimiento)
    sesion.commit()
    return movimiento


@router.delete("/{movimiento_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_movimiento(movimiento_id: UUID, usuario: UsuarioActual, sesion: Sesion) -> None:
    """Elimina un `Movimiento` del usuario."""
    sesion.delete(_movimiento_del_usuario(sesion, usuario, movimiento_id))
    sesion.commit()
