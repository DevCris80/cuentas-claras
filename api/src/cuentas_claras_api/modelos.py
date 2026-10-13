"""Tablas de negocio. Todas llevan `usuario_id`: el id del usuario en Supabase Auth."""

from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from uuid import UUID, uuid4

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from cuentas_claras_api.db import Base

__all__ = [
    "CATEGORIA_NOMBRE_UNICO",
    "Base",
    "Categoria",
    "Cuenta",
    "Movimiento",
    "TipoDeCategoria",
    "TipoDeCuenta",
    "Transferencia",
]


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


# Nombre del índice único de `categoria`: la API lo reconoce para responder 409.
CATEGORIA_NOMBRE_UNICO = "uq_categoria_usuario_tipo_nombre"


class TipoDeCategoria(StrEnum):
    INGRESO = "ingreso"
    GASTO = "gasto"


class Categoria(Base):
    """Etiqueta con la que el `Usuario` clasifica sus `Movimiento`s."""

    __tablename__ = "categoria"
    __table_args__ = (
        # El nombre es único por usuario y tipo, sin distinguir mayúsculas de minúsculas.
        sa.Index(
            CATEGORIA_NOMBRE_UNICO,
            "usuario_id",
            "tipo",
            sa.text("lower(nombre)"),
            unique=True,
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    usuario_id: Mapped[UUID] = mapped_column(index=True)
    nombre: Mapped[str] = mapped_column(sa.String(60))
    tipo: Mapped[TipoDeCategoria] = mapped_column(
        sa.Enum(
            TipoDeCategoria,
            native_enum=False,
            length=20,
            values_callable=lambda e: [m.value for m in e],
        )
    )
    fecha_creacion: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )


class Movimiento(Base):
    """Ingreso o gasto individual, de una `Cuenta` y clasificado con una `Categoría`."""

    __tablename__ = "movimiento"
    __table_args__ = (sa.CheckConstraint("monto > 0", name="ck_movimiento_monto_positivo"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    usuario_id: Mapped[UUID] = mapped_column(index=True)
    # RESTRICT: una `Cuenta` o `Categoría` con Movimientos no se puede eliminar (409).
    cuenta_id: Mapped[UUID] = mapped_column(
        sa.ForeignKey(Cuenta.id, ondelete="RESTRICT"), index=True
    )
    categoria_id: Mapped[UUID] = mapped_column(
        sa.ForeignKey(Categoria.id, ondelete="RESTRICT"), index=True
    )
    # Redundante con `Categoria.tipo` (la API exige que coincidan): evita el join en
    # cada listado, saldo y reporte.
    tipo: Mapped[TipoDeCategoria] = mapped_column(
        sa.Enum(
            TipoDeCategoria,
            native_enum=False,
            length=20,
            values_callable=lambda e: [m.value for m in e],
        )
    )
    monto: Mapped[Decimal] = mapped_column(sa.Numeric(14, 2))
    fecha: Mapped[date] = mapped_column(sa.Date)
    descripcion: Mapped[str] = mapped_column(sa.String(200), default="")
    fecha_creacion: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )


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
