"""Tablas del bot de Telegram. Se identifica al dueño por `usuario_id` o por `chat_id`."""

import hashlib
from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from uuid import UUID, uuid4

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from cuentas_claras_api.categorias.tablas import Categoria, TipoDeCategoria
from cuentas_claras_api.comun.tablas import enum_como_texto
from cuentas_claras_api.cuentas.tablas import Cuenta
from cuentas_claras_api.db import Base
from cuentas_claras_api.movimientos.tablas import Movimiento

# Nombres de las restricciones del vínculo 1:1: la API los reconoce para responder 409.
VINCULO_USUARIO_UNICO = "uq_vinculo_telegram_usuario_id"
VINCULO_CHAT_UNICO = "uq_vinculo_telegram_chat_id"


def hashear_codigo(codigo: str) -> str:
    """SHA-256 en hexadecimal: lo único que se guarda de un código de vinculación."""
    return hashlib.sha256(codigo.encode()).hexdigest()


class EstadoDeBorrador(StrEnum):
    INCOMPLETO = "incompleto"
    PENDIENTE = "pendiente"
    EDITANDO = "editando"
    CONFIRMADO = "confirmado"
    CANCELADO = "cancelado"
    EXPIRADO = "expirado"


class TipoDeEventoLimite(StrEnum):
    """Lo que cuenta para los topes de uso por chat."""

    LLM = "llm"
    VINCULAR_FALLIDO = "vincular_fallido"


class VinculoTelegram(Base):
    """Vínculo activo entre un `Usuario` y su chat de Telegram, estrictamente 1:1."""

    __tablename__ = "vinculo_telegram"
    __table_args__ = (
        sa.UniqueConstraint("usuario_id", name=VINCULO_USUARIO_UNICO),
        sa.UniqueConstraint("chat_id", name=VINCULO_CHAT_UNICO),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    usuario_id: Mapped[UUID]
    chat_id: Mapped[int] = mapped_column(sa.BigInteger)
    fecha_creacion: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )


class CodigoVinculacionTelegram(Base):
    """Código de un solo uso para vincular un chat. Solo se guarda su hash."""

    __tablename__ = "codigo_vinculacion_telegram"
    __table_args__ = (
        sa.UniqueConstraint("codigo_hash", name="uq_codigo_vinculacion_telegram_codigo_hash"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    usuario_id: Mapped[UUID] = mapped_column(index=True)
    codigo_hash: Mapped[str] = mapped_column(sa.String(64))
    expira_en: Mapped[datetime] = mapped_column(sa.DateTime(timezone=True))
    usado_en: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True))
    fecha_creacion: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )


class ActualizacionTelegram(Base):
    """`update_id` ya recibido: Telegram reintenta y cada uno se procesa una sola vez."""

    __tablename__ = "actualizacion_telegram"

    update_id: Mapped[int] = mapped_column(sa.BigInteger, primary_key=True, autoincrement=False)
    fecha_creacion: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )


class BorradorTelegram(Base):
    """Propuesta de `Movimiento` que espera al usuario; no es un `Movimiento`.

    Si `es_edicion`, son los cambios a `movimiento_id`: un campo nulo es uno que no cambia.
    """

    __tablename__ = "borrador_telegram"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    usuario_id: Mapped[UUID]
    chat_id: Mapped[int] = mapped_column(sa.BigInteger, index=True)
    estado: Mapped[EstadoDeBorrador] = mapped_column(enum_como_texto(EstadoDeBorrador))
    es_edicion: Mapped[bool] = mapped_column(default=False, server_default=sa.false())
    # SET NULL: borrar desde la app un `Movimiento`, `Cuenta` o `Categoría` no lo impide
    # un borrador del bot.
    movimiento_id: Mapped[UUID | None] = mapped_column(
        sa.ForeignKey(Movimiento.id, ondelete="SET NULL")
    )
    tipo: Mapped[TipoDeCategoria | None] = mapped_column(enum_como_texto(TipoDeCategoria))
    monto: Mapped[Decimal | None] = mapped_column(sa.Numeric(14, 2))
    cuenta_id: Mapped[UUID | None] = mapped_column(sa.ForeignKey(Cuenta.id, ondelete="SET NULL"))
    categoria_id: Mapped[UUID | None] = mapped_column(
        sa.ForeignKey(Categoria.id, ondelete="SET NULL")
    )
    fecha: Mapped[date | None] = mapped_column(sa.Date)
    descripcion: Mapped[str | None] = mapped_column(sa.String(200))
    campo_en_edicion: Mapped[str | None] = mapped_column(sa.String(20))
    mensaje_original: Mapped[str] = mapped_column(sa.String(500), default="", server_default="")
    expira_en: Mapped[datetime] = mapped_column(sa.DateTime(timezone=True))
    fecha_creacion: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )
    fecha_actualizacion: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()
    )


class EventoLimiteTelegram(Base):
    """Un uso que descuenta del tope de un chat (llamada al LLM o `/vincular` fallido)."""

    __tablename__ = "evento_limite_telegram"
    __table_args__ = (
        sa.Index("ix_evento_limite_telegram_chat_tipo_fecha", "chat_id", "tipo", "fecha_creacion"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    chat_id: Mapped[int] = mapped_column(sa.BigInteger)
    # Valores de `TipoDeEventoLimite`.
    tipo: Mapped[str] = mapped_column(sa.String(30))
    fecha_creacion: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )
