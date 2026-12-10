"""Tablas de los `Bolsillo`s. Todas llevan `usuario_id`: el id del usuario en Supabase Auth."""

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID, uuid4

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from cuentas_claras_api.categorias.tablas import Categoria
from cuentas_claras_api.comun.tablas import COLOR_POR_DEFECTO
from cuentas_claras_api.cuentas.tablas import Cuenta
from cuentas_claras_api.db import Base


class Bolsillo(Base):
    """Cupo recargable para una `Categoría` de gasto; no aparta saldo real (ADR-0007)."""

    __tablename__ = "bolsillo"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    usuario_id: Mapped[UUID] = mapped_column(index=True)
    # La API no deja eliminar una `Categoría` con `Bolsillo`s.
    categoria_id: Mapped[UUID] = mapped_column(
        sa.ForeignKey(Categoria.id, ondelete="CASCADE"), index=True
    )
    nombre: Mapped[str] = mapped_column(sa.String(80))
    color: Mapped[str] = mapped_column(
        sa.String(20), default=COLOR_POR_DEFECTO, server_default=COLOR_POR_DEFECTO.value
    )
    fecha_creacion: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )


class CuentaSugerida(Base):
    """Una `Cuenta` desde la que se suele gastar el `Bolsillo`."""

    __tablename__ = "cuenta_sugerida"

    bolsillo_id: Mapped[UUID] = mapped_column(
        sa.ForeignKey(Bolsillo.id, ondelete="CASCADE"), primary_key=True
    )
    cuenta_id: Mapped[UUID] = mapped_column(
        sa.ForeignKey(Cuenta.id, ondelete="CASCADE"), primary_key=True, index=True
    )
    usuario_id: Mapped[UUID] = mapped_column(index=True)


class Ciclo(Base):
    """Período de un `Bolsillo` entre dos cierres. El actual no tiene `fecha_cierre`."""

    __tablename__ = "ciclo"
    __table_args__ = (
        sa.Index(
            "uq_ciclo_abierto_por_bolsillo",
            "bolsillo_id",
            unique=True,
            postgresql_where=sa.text("fecha_cierre IS NULL"),
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    usuario_id: Mapped[UUID] = mapped_column(index=True)
    bolsillo_id: Mapped[UUID] = mapped_column(
        sa.ForeignKey(Bolsillo.id, ondelete="CASCADE"), index=True
    )
    fecha_inicio: Mapped[date] = mapped_column(sa.Date)
    fecha_cierre: Mapped[date | None] = mapped_column(sa.Date)
    # Si recibe lo disponible del anterior. El monto no se guarda: se calcula al leer.
    arrastra: Mapped[bool] = mapped_column(default=False, server_default=sa.false())


class Recarga(Base):
    """Plata que amplía el cupo de un `Ciclo` sin reiniciarlo."""

    __tablename__ = "recarga"
    __table_args__ = (sa.CheckConstraint("monto > 0", name="ck_recarga_monto_positivo"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    usuario_id: Mapped[UUID] = mapped_column(index=True)
    ciclo_id: Mapped[UUID] = mapped_column(sa.ForeignKey(Ciclo.id, ondelete="CASCADE"), index=True)
    monto: Mapped[Decimal] = mapped_column(sa.Numeric(14, 2))
    fecha: Mapped[date] = mapped_column(sa.Date)
    # El ingreso que la originó, si fue uno: eliminarlo se la lleva. Por nombre porque
    # `movimientos.tablas` ya importa este módulo.
    movimiento_id: Mapped[UUID | None] = mapped_column(
        sa.ForeignKey("app.movimiento.id", ondelete="CASCADE"), index=True, unique=True
    )
    fecha_creacion: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )
