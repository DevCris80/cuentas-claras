"""Tabla de las `Transferencia`s. Todas llevan `usuario_id`: el id del usuario en Supabase Auth."""

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID, uuid4

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from cuentas_claras_api.cuentas.tablas import Cuenta
from cuentas_claras_api.db import Base


class Transferencia(Base):
    """Traslado de dinero entre dos `Cuenta`s del mismo `Usuario` (ADR-0004).

    No lleva `Categoría`: no es ingreso ni gasto, solo cambia el saldo de ambas `Cuenta`s.
    """

    __tablename__ = "transferencia"
    __table_args__ = (
        sa.CheckConstraint("monto > 0", name="ck_transferencia_monto_positivo"),
        sa.CheckConstraint(
            "cuenta_origen_id <> cuenta_destino_id", name="ck_transferencia_cuentas_distintas"
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    usuario_id: Mapped[UUID] = mapped_column(index=True)
    # RESTRICT: una `Cuenta` con `Transferencia`s no se puede eliminar (la API responde 409).
    cuenta_origen_id: Mapped[UUID] = mapped_column(
        sa.ForeignKey(Cuenta.id, ondelete="RESTRICT"), index=True
    )
    cuenta_destino_id: Mapped[UUID] = mapped_column(
        sa.ForeignKey(Cuenta.id, ondelete="RESTRICT"), index=True
    )
    monto: Mapped[Decimal] = mapped_column(sa.Numeric(14, 2))
    fecha: Mapped[date] = mapped_column(sa.Date)
    descripcion: Mapped[str] = mapped_column(sa.String(200), default="")
    fecha_creacion: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )
