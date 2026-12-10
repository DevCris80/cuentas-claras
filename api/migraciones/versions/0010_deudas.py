"""datos propios de las deudas

Revision ID: 0010_deudas
Revises: 0008_metas_de_ahorro

Aditiva: solo crea la tabla. La columna `cuenta.tipo` es texto y ya admite `deuda` (ADR-0001).
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0010_deudas"
down_revision: str | None = "0008_metas_de_ahorro"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "deuda",
        sa.Column("cuenta_id", sa.Uuid(), nullable=False),
        sa.Column("usuario_id", sa.Uuid(), nullable=False),
        sa.Column(
            "tipo_deuda",
            sa.Enum(
                "tarjeta_de_credito",
                "prestamo_bancario",
                "prestamo_personal",
                name="tipodedeuda",
                native_enum=False,
                length=20,
                schema="app",
            ),
            nullable=False,
        ),
        sa.Column("tasa_ea", sa.Numeric(precision=8, scale=6), nullable=True),
        sa.Column("cuota", sa.Numeric(precision=14, scale=2), nullable=True),
        sa.Column("dia_de_pago", sa.SmallInteger(), nullable=True),
        sa.Column("dia_de_corte", sa.SmallInteger(), nullable=True),
        sa.Column("cuota_de_manejo", sa.Numeric(precision=14, scale=2), nullable=True),
        sa.CheckConstraint("tasa_ea IS NULL OR tasa_ea >= 0", name="ck_deuda_tasa_no_negativa"),
        sa.CheckConstraint("cuota IS NULL OR cuota > 0", name="ck_deuda_cuota_positiva"),
        sa.CheckConstraint(
            "cuota_de_manejo IS NULL OR cuota_de_manejo > 0",
            name="ck_deuda_cuota_de_manejo_positiva",
        ),
        sa.CheckConstraint(
            "dia_de_pago IS NULL OR dia_de_pago BETWEEN 1 AND 31",
            name="ck_deuda_dia_de_pago",
        ),
        sa.CheckConstraint(
            "dia_de_corte IS NULL OR dia_de_corte BETWEEN 1 AND 31",
            name="ck_deuda_dia_de_corte",
        ),
        sa.ForeignKeyConstraint(["cuenta_id"], ["app.cuenta.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("cuenta_id"),
        schema="app",
    )
    op.create_index(op.f("ix_app_deuda_usuario_id"), "deuda", ["usuario_id"], schema="app")


def downgrade() -> None:
    op.drop_index(op.f("ix_app_deuda_usuario_id"), table_name="deuda", schema="app")
    op.drop_table("deuda", schema="app")
