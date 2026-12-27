"""Topes de uso por chat, contados en Postgres: valen para todas las instancias de la API."""

from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from cuentas_claras_api.telegram.tablas import EventoLimiteTelegram, TipoDeEventoLimite


def bloquear_chat(sesion: Session, chat_id: int) -> None:
    """Pone en fila las transacciones del mismo chat hasta el `commit`.

    Sin esto, dos updates simultáneos leerían el mismo conteo y ambos pasarían el tope.
    """
    sesion.execute(select(func.pg_advisory_xact_lock(chat_id)))


def alcanza_el_tope(
    sesion: Session, chat_id: int, tipo: TipoDeEventoLimite, *, maximo: int, ventana: timedelta
) -> bool:
    """Si el chat ya hizo `maximo` usos dentro de la ventana. Exige `bloquear_chat` antes."""
    usos = sesion.scalar(
        select(func.count())
        .select_from(EventoLimiteTelegram)
        .where(
            EventoLimiteTelegram.chat_id == chat_id,
            EventoLimiteTelegram.tipo == tipo,
            EventoLimiteTelegram.fecha_creacion > func.now() - ventana,
        )
    )
    return (usos or 0) >= maximo


def registrar_uso(sesion: Session, chat_id: int, tipo: TipoDeEventoLimite) -> None:
    sesion.add(EventoLimiteTelegram(chat_id=chat_id, tipo=tipo))
