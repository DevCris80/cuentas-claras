"""Tablas de los `Presupuesto`s. Todas llevan `usuario_id`: el id del usuario en Supabase Auth."""

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID, uuid4

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from cuentas_claras_api.categorias.tablas import Categoria
from cuentas_claras_api.db import Base

# Nombre de la restricción única de `presupuesto`: la API la reconoce para responder 409.
PRESUPUESTO_UNICO = "uq_presupuesto_usuario_categoria"


class Presupuesto(Base):
    """Límite de gasto mensual de una `Categoría` de gasto. Sus límites van aparte, por mes."""

    __tablename__ = "presupuesto"
    __table_args__ = (sa.UniqueConstraint("usuario_id", "categoria_id", name=PRESUPUESTO_UNICO),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    usuario_id: Mapped[UUID] = mapped_column(index=True)
    # CASCADE: eliminar una `Categoría` sin Movimientos se lleva su `Presupuesto`.
    categoria_id: Mapped[UUID] = mapped_column(
        sa.ForeignKey(Categoria.id, ondelete="CASCADE"), index=True
    )
    fecha_creacion: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )


class LimiteDePresupuesto(Base):
    """El límite que rige desde `mes` (su día 1) hasta que haya otro posterior."""

    __tablename__ = "limite_de_presupuesto"
    __table_args__ = (sa.CheckConstraint("limite > 0", name="ck_limite_de_presupuesto_positivo"),)

    presupuesto_id: Mapped[UUID] = mapped_column(
        sa.ForeignKey(Presupuesto.id, ondelete="CASCADE"), primary_key=True
    )
    mes: Mapped[date] = mapped_column(sa.Date, primary_key=True)
    usuario_id: Mapped[UUID] = mapped_column(index=True)
    limite: Mapped[Decimal] = mapped_column(sa.Numeric(14, 2))
