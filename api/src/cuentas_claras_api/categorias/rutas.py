from collections.abc import Sequence
from uuid import UUID

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from cuentas_claras_api.auth import Usuario, UsuarioActual
from cuentas_claras_api.bolsillos.tablas import Bolsillo
from cuentas_claras_api.categorias.peticiones import CategoriaEditada, CategoriaNueva
from cuentas_claras_api.categorias.predefinidas import crear_si_es_la_primera_vez
from cuentas_claras_api.categorias.respuestas import CategoriaLeida
from cuentas_claras_api.categorias.tablas import (
    CATEGORIA_NOMBRE_UNICO,
    Categoria,
    TipoDeCategoria,
)
from cuentas_claras_api.comun.propios import propio
from cuentas_claras_api.db import Sesion
from cuentas_claras_api.errores import conflicto_si_repite

router = APIRouter(prefix="/categorias", tags=["categorías"])


def _categoria_del_usuario(sesion: Session, usuario: Usuario, categoria_id: UUID) -> Categoria:
    """La `Categoría` pedida, o 404 si no existe o es de otro usuario."""
    return propio(sesion, Categoria, usuario, categoria_id, "La categoría no existe")


def _guardar(sesion: Session, categoria: Categoria) -> None:
    """Confirma los cambios, o 409 si el usuario ya tiene ese nombre en ese tipo.

    La unicidad la decide la base de datos (índice único), no una consulta previa:
    así dos peticiones simultáneas no pueden colar un duplicado.
    """
    repetida = f"Ya tienes una categoría de {categoria.tipo} llamada «{categoria.nombre}»"
    with conflicto_si_repite(sesion, CATEGORIA_NOMBRE_UNICO, repetida):
        sesion.commit()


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
    """Elimina una `Categoría` del usuario, salvo que tenga `Movimiento`s o `Bolsillo`s: 409."""
    categoria = _categoria_del_usuario(sesion, usuario, categoria_id)
    if sesion.scalar(select(Bolsillo.id).where(Bolsillo.categoria_id == categoria.id).limit(1)):
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Elimina primero los bolsillos de esta categoría"
        )
    sesion.delete(categoria)
    try:
        sesion.commit()
    except IntegrityError as error:
        # Lo impide la base de datos: la clave foránea de `movimiento` es RESTRICT.
        sesion.rollback()
        raise HTTPException(
            status.HTTP_409_CONFLICT, "No se puede eliminar una categoría que tiene movimientos"
        ) from error
