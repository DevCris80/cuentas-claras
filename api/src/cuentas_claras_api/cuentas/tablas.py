"""Tablas de las `Cuenta`s. Todas llevan `usuario_id`: el id del usuario en Supabase Auth."""

from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from uuid import UUID, uuid4

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from cuentas_claras_api.comun.tablas import COLOR_POR_DEFECTO, enum_como_texto
from cuentas_claras_api.db import Base


class TipoDeCuenta(StrEnum):
    DIGITAL = "digital"
    EFECTIVO = "efectivo"
    DEUDA = "deuda"


class Cuenta(Base):
    """Origen o destino real del dinero. Su saldo no se guarda: se calcula (ver `consultas.py`)."""

    __tablename__ = "cuenta"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    usuario_id: Mapped[UUID] = mapped_column(index=True)
    nombre: Mapped[str] = mapped_column(sa.String(80))
    # Columna discriminadora, guardada como texto y no como enum nativo de Postgres:
    # la Fase 2 le suma `Deuda` como un valor más sin migrar la tabla (ADR-0001).
    tipo: Mapped[TipoDeCuenta] = mapped_column(enum_como_texto(TipoDeCuenta))
    saldo_inicial: Mapped[Decimal] = mapped_column(sa.Numeric(14, 2))
    fecha_saldo_inicial: Mapped[date] = mapped_column(sa.Date)
    # Con valor por defecto en la base: la API anterior sigue creando Cuentas durante el despliegue.
    # Texto libre y no el enum: también guarda colores propios en hex.
    color: Mapped[str] = mapped_column(
        sa.String(20), default=COLOR_POR_DEFECTO, server_default=COLOR_POR_DEFECTO.value
    )
    fecha_creacion: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )
