"""Tabla de los `Movimiento`s. Todas llevan `usuario_id`: el id del usuario en Supabase Auth."""

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID, uuid4

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, column_property, declared_attr, mapped_column

from cuentas_claras_api.bolsillos.tablas import Bolsillo, Ciclo, Recarga
from cuentas_claras_api.categorias.tablas import Categoria, TipoDeCategoria
from cuentas_claras_api.comun.tablas import enum_como_texto
from cuentas_claras_api.cuentas.tablas import Cuenta
from cuentas_claras_api.db import Base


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
    # Solo en gastos, y de la misma `Categoría` (lo exige la API). Eliminar el `Bolsillo`
    # deja el `Movimiento` sin vínculo.
    bolsillo_id: Mapped[UUID | None] = mapped_column(
        sa.ForeignKey(Bolsillo.id, ondelete="SET NULL"), index=True
    )
    # Redundante con `Categoria.tipo` (la API exige que coincidan): evita el join en
    # cada listado, saldo y reporte.
    tipo: Mapped[TipoDeCategoria] = mapped_column(enum_como_texto(TipoDeCategoria))
    monto: Mapped[Decimal] = mapped_column(sa.Numeric(14, 2))
    fecha: Mapped[date] = mapped_column(sa.Date)
    descripcion: Mapped[str] = mapped_column(sa.String(200), default="")
    fecha_creacion: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )

    @declared_attr
    def recarga_bolsillo_id(cls) -> Mapped[UUID | None]:
        """El `Bolsillo` que este ingreso recargó, si recargó alguno. Solo lectura."""
        return column_property(
            sa.select(Ciclo.bolsillo_id)
            .join(Recarga, Recarga.ciclo_id == Ciclo.id)
            .where(Recarga.movimiento_id == cls.id)
            .correlate_except(Ciclo, Recarga)
            .scalar_subquery()
        )
