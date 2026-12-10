from collections.abc import Sequence
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, ConfigDict, StringConstraints
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from cuentas_claras_api.auth import Usuario, UsuarioActual
from cuentas_claras_api.categorias_iniciales import crear_si_es_la_primera_vez
from cuentas_claras_api.db import Sesion
from cuentas_claras_api.esquemas import ColorElegido
from cuentas_claras_api.modelos import (
    CATEGORIA_NOMBRE_UNICO,
    COLOR_POR_DEFECTO,
    ICONO_POR_DEFECTO,
    Categoria,
    Icono,
    TipoDeCategoria,
)
from cuentas_claras_api.propios import propio

router = APIRouter(prefix="/categorias", tags=["categorías"])

Nombre = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)]


class CategoriaNueva(BaseModel):
    nombre: Nombre
    tipo: TipoDeCategoria
    color: ColorElegido = COLOR_POR_DEFECTO
    icono: Icono = ICONO_POR_DEFECTO


class CategoriaEditada(BaseModel):
    # El tipo no es editable: mandarlo es un error, no un campo que se ignora en silencio.
    model_config = ConfigDict(extra="forbid")

    nombre: Nombre | None = None
    color: ColorElegido | None = None
    icono: Icono | None = None


class CategoriaLeida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    nombre: str
    tipo: TipoDeCategoria
    color: str
    icono: Icono


def _categoria_del_usuario(sesion: Session, usuario: Usuario, categoria_id: UUID) -> Categoria:
    """La `Categoría` pedida, o 404 si no existe o es de otro usuario."""
    return propio(sesion, Categoria, usuario, categoria_id, "La categoría no existe")


def _guardar(sesion: Session, categoria: Categoria) -> None:
    """Confirma los cambios, o 409 si el usuario ya tiene ese nombre en ese tipo.

    La unicidad la decide la base de datos (índice único), no una consulta previa:
    así dos peticiones simultáneas no pueden colar un duplicado.
    """
    nombre, tipo = categoria.nombre, categoria.tipo
    try:
        sesion.commit()
    except IntegrityError as error:
        sesion.rollback()
        diagnostico = getattr(error.orig, "diag", None)
        if getattr(diagnostico, "constraint_name", None) != CATEGORIA_NOMBRE_UNICO:
            raise
        raise HTTPException(
            status.HTTP_409_CONFLICT, f"Ya tienes una categoría de {tipo} llamada «{nombre}»"
        ) from error


@router.post("", status_code=status.HTTP_201_CREATED, response_model=CategoriaLeida)
def crear_categoria(datos: CategoriaNueva, usuario: UsuarioActual, sesion: Sesion) -> Categoria:
    """Crea una `Categoría` del usuario."""
    categoria = Categoria(usuario_id=usuario.id, **datos.model_dump())
    sesion.add(categoria)
    _guardar(sesion, categoria)
    return categoria


@router.get("", response_model=list[CategoriaLeida])
def listar_categorias(
    usuario: UsuarioActual, sesion: Sesion, tipo: TipoDeCategoria | None = None
) -> Sequence[Categoria]:
    """Las `Categoría`s del usuario, ordenadas por tipo y luego por nombre.

    La primera vez le crea las predefinidas.
    """
    crear_si_es_la_primera_vez(sesion, usuario.id)
    consulta = (
        select(Categoria)
        .where(Categoria.usuario_id == usuario.id)
        .order_by(Categoria.tipo, func.lower(Categoria.nombre), Categoria.nombre)
    )
    if tipo is not None:
        consulta = consulta.where(Categoria.tipo == tipo)
    return sesion.scalars(consulta).all()


@router.patch("/{categoria_id}", response_model=CategoriaLeida)
def editar_categoria(
    categoria_id: UUID, cambios: CategoriaEditada, usuario: UsuarioActual, sesion: Sesion
) -> Categoria:
    """Cambia el nombre, el color o el ícono de una `Categoría`; lo que no se envía no cambia.

    Su tipo no se puede cambiar.
    """
    categoria = _categoria_del_usuario(sesion, usuario, categoria_id)
    for campo, valor in cambios.model_dump(exclude_none=True).items():
        setattr(categoria, campo, valor)
    _guardar(sesion, categoria)
    return categoria


@router.delete("/{categoria_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_categoria(categoria_id: UUID, usuario: UsuarioActual, sesion: Sesion) -> None:
    """Elimina una `Categoría` del usuario, salvo que tenga `Movimiento`s: 409."""
    sesion.delete(_categoria_del_usuario(sesion, usuario, categoria_id))
    try:
        sesion.commit()
    except IntegrityError as error:
        # Lo impide la base de datos: la clave foránea de `movimiento` es RESTRICT.
        sesion.rollback()
        raise HTTPException(
            status.HTTP_409_CONFLICT, "No se puede eliminar una categoría que tiene movimientos"
        ) from error
