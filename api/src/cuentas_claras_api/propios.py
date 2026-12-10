"""Buscar un registro por id acotado al usuario de la sesión."""

from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from cuentas_claras_api.auth import Usuario
from cuentas_claras_api.modelos import (
    Categoria,
    Cuenta,
    MetaDeAhorro,
    Movimiento,
    Presupuesto,
    Transferencia,
)


def propio[T: Cuenta | Categoria | MetaDeAhorro | Movimiento | Presupuesto | Transferencia](
    sesion: Session,
    modelo: type[T],
    usuario: Usuario,
    registro_id: UUID,
    no_existe: str,
    *,
    bloquear: bool = False,
) -> T:
    """El registro pedido, o 404 con `no_existe` si no existe o es de otro usuario.

    Lo de otro usuario es como si no existiera.
    """
    registro = sesion.get(
        modelo,
        registro_id,
        with_for_update=True if bloquear else None,
        populate_existing=bloquear,
    )
    if registro is None or registro.usuario_id != usuario.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, no_existe)
    return registro
