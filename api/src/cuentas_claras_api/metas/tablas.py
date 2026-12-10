"""Tablas de las `MetaDeAhorro`s. Todas llevan `usuario_id`: el id del usuario en Supabase Auth."""

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID, uuid4

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from cuentas_claras_api.comun.tablas import COLOR_POR_DEFECTO
from cuentas_claras_api.db import Base


class MetaDeAhorro(Base):
    """Ahorro con monto objetivo y fecha objetivo opcionales; avanza solo con sus `Abono`s."""

    __tablename__ = "meta_de_ahorro"
    __table_args__ = (
        sa.CheckConstraint("monto_objetivo > 0", name="ck_meta_de_ahorro_monto_positivo"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    usuario_id: Mapped[UUID] = mapped_column(index=True)
    nombre: Mapped[str] = mapped_column(sa.String(80))
    # Sin él es un ahorro sin meta: no hay porcentaje ni fecha objetivo.
    monto_objetivo: Mapped[Decimal | None] = mapped_column(sa.Numeric(14, 2))
    fecha_objetivo: Mapped[date | None] = mapped_column(sa.Date)
    color: Mapped[str] = mapped_column(
        sa.String(20), default=COLOR_POR_DEFECTO, server_default=COLOR_POR_DEFECTO.value
    )
    fecha_creacion: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )


class Abono(Base):
    """Dinero apartado para una `MetaDeAhorro` (negativo si se retira); no toca saldos reales."""

    __tablename__ = "abono"
    __table_args__ = (sa.CheckConstraint("monto <> 0", name="ck_abono_monto_distinto_de_cero"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    usuario_id: Mapped[UUID] = mapped_column(index=True)
    # CASCADE: eliminar una `MetaDeAhorro` se lleva sus `Abono`s.
    meta_id: Mapped[UUID] = mapped_column(
        sa.ForeignKey(MetaDeAhorro.id, ondelete="CASCADE"), index=True
    )
    monto: Mapped[Decimal] = mapped_column(sa.Numeric(14, 2))
    fecha: Mapped[date] = mapped_column(sa.Date)
    nota: Mapped[str] = mapped_column(sa.String(200), default="")
    fecha_creacion: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )
