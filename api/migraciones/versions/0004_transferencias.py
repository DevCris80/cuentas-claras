"""transferencias

Revision ID: 0004_transferencias
Revises: 0003_movimientos
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004_transferencias"
down_revision: str | None = "0003_movimientos"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "transferencia",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("usuario_id", sa.Uuid(), nullable=False),
        sa.Column("cuenta_origen_id", sa.Uuid(), nullable=False),
        sa.Column("cuenta_destino_id", sa.Uuid(), nullable=False),
        sa.Column("monto", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("fecha", sa.Date(), nullable=False),
        sa.Column("descripcion", sa.String(length=200), nullable=False),
        sa.Column(
            "fecha_creacion",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "cuenta_origen_id <> cuenta_destino_id", name="ck_transferencia_cuentas_distintas"
        ),
        sa.CheckConstraint("monto > 0", name="ck_transferencia_monto_positivo"),
        sa.ForeignKeyConstraint(["cuenta_destino_id"], ["app.cuenta.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["cuenta_origen_id"], ["app.cuenta.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        schema="app",
    )
    op.create_index(
        op.f("ix_app_transferencia_cuenta_destino_id"),
        "transferencia",
        ["cuenta_destino_id"],
        unique=False,
        schema="app",
    )
    op.create_index(
        op.f("ix_app_transferencia_cuenta_origen_id"),
        "transferencia",
        ["cuenta_origen_id"],
        unique=False,
        schema="app",
    )
    op.create_index(
        op.f("ix_app_transferencia_usuario_id"),
        "transferencia",
        ["usuario_id"],
        unique=False,
        schema="app",
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_app_transferencia_usuario_id"), table_name="transferencia", schema="app")
    op.drop_index(
        op.f("ix_app_transferencia_cuenta_origen_id"), table_name="transferencia", schema="app"
    )
    op.drop_index(
        op.f("ix_app_transferencia_cuenta_destino_id"), table_name="transferencia", schema="app"
    )
    op.drop_table("transferencia", schema="app")
