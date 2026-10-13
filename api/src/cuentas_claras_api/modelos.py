"""Tablas de negocio. Todas llevan `usuario_id`: el id del usuario en Supabase Auth."""

from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from uuid import UUID, uuid4

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from cuentas_claras_api.db import Base

__all__ = ["Base", "Cuenta", "TipoDeCuenta"]


class TipoDeCuenta(StrEnum):
    DIGITAL = "digital"
    EFECTIVO = "efectivo"


class Cuenta(Base):
    """Origen o destino real del dinero. Su saldo no se guarda: se calcula (ver `saldos.py`)."""

    __tablename__ = "cuenta"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    usuario_id: Mapped[UUID] = mapped_column(index=True)
    nombre: Mapped[str] = mapped_column(sa.String(80))
    # Columna discriminadora, guardada como texto y no como enum nativo de Postgres:
    # la Fase 2 le suma `Deuda` como un valor más sin migrar la tabla (ADR-0001).
    tipo: Mapped[TipoDeCuenta] = mapped_column(
        sa.Enum(
            TipoDeCuenta,
            native_enum=False,
            length=20,
            values_callable=lambda e: [m.value for m in e],
        )
    )
    saldo_inicial: Mapped[Decimal] = mapped_column(sa.Numeric(14, 2))
    fecha_saldo_inicial: Mapped[date] = mapped_column(sa.Date)
    fecha_creacion: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )
