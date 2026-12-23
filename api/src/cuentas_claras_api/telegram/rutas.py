import secrets
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from cuentas_claras_api.auth import Usuario, UsuarioActual
from cuentas_claras_api.db import Sesion
from cuentas_claras_api.telegram.respuestas import CodigoVinculacionCreado
from cuentas_claras_api.telegram.tablas import (
    CodigoVinculacionTelegram,
    VinculoTelegram,
    hashear_codigo,
)

router = APIRouter(prefix="/telegram", tags=["telegram"])

VIGENCIA_DEL_CODIGO = timedelta(minutes=10)


def _vinculo_del_usuario(sesion: Session, usuario: Usuario) -> VinculoTelegram | None:
    return sesion.scalar(select(VinculoTelegram).where(VinculoTelegram.usuario_id == usuario.id))


def _invalidar_codigos_pendientes(sesion: Session, usuario: Usuario, ahora: datetime) -> None:
    """Invalida códigos sin usar del usuario para que nunca queden códigos viejos vigentes."""
    sesion.execute(
        update(CodigoVinculacionTelegram)
        .where(
            CodigoVinculacionTelegram.usuario_id == usuario.id,
            CodigoVinculacionTelegram.usado_en.is_(None),
        )
        .values(usado_en=ahora)
    )


@router.post("/codigo-vinculacion", status_code=status.HTTP_201_CREATED)
def crear_codigo_de_vinculacion(usuario: UsuarioActual, sesion: Sesion) -> CodigoVinculacionCreado:
    """Genera un código de un solo uso, válido 10 minutos, para `/vincular` en Telegram.

    El código solo se muestra en esta respuesta y reemplaza cualquier código pendiente anterior.
    Con un vínculo activo responde 409.
    """
    if _vinculo_del_usuario(sesion, usuario) is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Ya tienes una cuenta de Telegram vinculada")
    ahora = datetime.now(UTC)
    _invalidar_codigos_pendientes(sesion, usuario, ahora)
    codigo = secrets.token_urlsafe(12)
    expira_en = ahora + VIGENCIA_DEL_CODIGO
    sesion.add(
        CodigoVinculacionTelegram(
            usuario_id=usuario.id, codigo_hash=hashear_codigo(codigo), expira_en=expira_en
        )
    )
    sesion.commit()
    return CodigoVinculacionCreado(codigo=codigo, expira_en=expira_en)


@router.delete("/vinculo", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_vinculo(usuario: UsuarioActual, sesion: Sesion) -> None:
    """Desvincula el chat de Telegram del usuario e invalida códigos pendientes."""
    vinculo = _vinculo_del_usuario(sesion, usuario)
    if vinculo is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No tienes una cuenta de Telegram vinculada")
    _invalidar_codigos_pendientes(sesion, usuario, datetime.now(UTC))
    sesion.delete(vinculo)
    sesion.commit()
