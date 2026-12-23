"""Vínculo 1:1 entre un `Usuario` y su chat: lo comparten la API con JWT y el bot."""

from datetime import UTC, datetime
from enum import Enum, auto
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from cuentas_claras_api.telegram.tablas import (
    CodigoVinculacionTelegram,
    VinculoTelegram,
    hashear_codigo,
)


class ResultadoDeCanje(Enum):
    VINCULADO = auto()
    CODIGO_INVALIDO = auto()
    USUARIO_YA_VINCULADO = auto()


def vinculo_del_usuario(sesion: Session, usuario_id: UUID) -> VinculoTelegram | None:
    return sesion.scalar(select(VinculoTelegram).where(VinculoTelegram.usuario_id == usuario_id))


def vinculo_del_chat(sesion: Session, chat_id: int) -> VinculoTelegram | None:
    return sesion.scalar(select(VinculoTelegram).where(VinculoTelegram.chat_id == chat_id))


def invalidar_codigos_pendientes(sesion: Session, usuario_id: UUID) -> None:
    """Invalida códigos sin usar del usuario para que nunca queden códigos viejos vigentes."""
    sesion.execute(
        update(CodigoVinculacionTelegram)
        .where(
            CodigoVinculacionTelegram.usuario_id == usuario_id,
            CodigoVinculacionTelegram.usado_en.is_(None),
        )
        .values(usado_en=datetime.now(UTC))
    )


def desvincular(sesion: Session, vinculo: VinculoTelegram) -> None:
    invalidar_codigos_pendientes(sesion, vinculo.usuario_id)
    sesion.delete(vinculo)


def canjear_codigo(sesion: Session, chat_id: int, codigo: str) -> ResultadoDeCanje:
    """Gasta el código y vincula el chat, que no debe tener ya un vínculo."""
    ahora = datetime.now(UTC)
    # Un solo UPDATE: de dos canjes simultáneos, el segundo ya lo encuentra usado.
    usuario_id = sesion.scalar(
        update(CodigoVinculacionTelegram)
        .where(
            CodigoVinculacionTelegram.codigo_hash == hashear_codigo(codigo),
            CodigoVinculacionTelegram.usado_en.is_(None),
            CodigoVinculacionTelegram.expira_en > ahora,
        )
        .values(usado_en=ahora)
        .returning(CodigoVinculacionTelegram.usuario_id)
    )
    if usuario_id is None:
        return ResultadoDeCanje.CODIGO_INVALIDO
    vinculado = sesion.scalar(
        insert(VinculoTelegram)
        .values(usuario_id=usuario_id, chat_id=chat_id)
        .on_conflict_do_nothing()
        .returning(VinculoTelegram.id)
    )
    if vinculado is None:
        return ResultadoDeCanje.USUARIO_YA_VINCULADO
    return ResultadoDeCanje.VINCULADO
