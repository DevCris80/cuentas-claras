"""Tabla de los datos propios de una `Deuda`, en relación 1:1 con `Cuenta`."""

from datetime import date
from decimal import Decimal
from enum import StrEnum
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from cuentas_claras_api.comun.tablas import enum_como_texto
from cuentas_claras_api.cuentas.tablas import Cuenta
from cuentas_claras_api.db import Base


class TipoDeDeuda(StrEnum):
    TARJETA_DE_CREDITO = "tarjeta_de_credito"
    PRESTAMO_BANCARIO = "prestamo_bancario"
    PRESTAMO_PERSONAL = "prestamo_personal"


class Deuda(Base):
    """Especialización de `Cuenta`: dinero que el usuario debe.

    El saldo vive en `Cuenta` (negativo cuando se debe); aquí van solo los datos propios.
    """

    __tablename__ = "deuda"
    __table_args__ = (
        sa.CheckConstraint(
            "dia_de_pago IS NULL OR dia_de_pago BETWEEN 1 AND 31", name="ck_deuda_dia_de_pago"
        ),
        sa.CheckConstraint(
            "dia_de_corte IS NULL OR dia_de_corte BETWEEN 1 AND 31",
            name="ck_deuda_dia_de_corte",
        ),
        sa.CheckConstraint("tasa_ea IS NULL OR tasa_ea >= 0", name="ck_deuda_tasa_no_negativa"),
        sa.CheckConstraint("cuota IS NULL OR cuota > 0", name="ck_deuda_cuota_positiva"),
        sa.CheckConstraint(
            "cuota_de_manejo IS NULL OR cuota_de_manejo > 0",
            name="ck_deuda_cuota_de_manejo_positiva",
        ),
    )

    # 1:1 con `Cuenta`: su id es el de la cuenta.
    cuenta_id: Mapped[UUID] = mapped_column(
        sa.ForeignKey(Cuenta.id, ondelete="CASCADE"), primary_key=True
    )
    usuario_id: Mapped[UUID] = mapped_column(index=True)
    tipo_deuda: Mapped[TipoDeDeuda] = mapped_column(enum_como_texto(TipoDeDeuda))
    # Tasa efectiva anual como fracción (0.245 = 24,5 %).
    tasa_ea: Mapped[Decimal | None] = mapped_column(sa.Numeric(8, 6))
    cuota: Mapped[Decimal | None] = mapped_column(sa.Numeric(14, 2))
    dia_de_pago: Mapped[int | None] = mapped_column(sa.SmallInteger)
    # Solo en tarjeta de crédito.
    dia_de_corte: Mapped[int | None] = mapped_column(sa.SmallInteger)
    cuota_de_manejo: Mapped[Decimal | None] = mapped_column(sa.Numeric(14, 2))
    # La fecha del último corte cuya cuota de manejo se registró u omitió.
    ultimo_corte_atendido: Mapped[date | None]
