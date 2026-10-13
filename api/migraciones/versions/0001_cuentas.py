"""cuentas

Revision ID: 0001_cuentas
Revises:
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001_cuentas"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "cuenta",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("usuario_id", sa.Uuid(), nullable=False),
        sa.Column("nombre", sa.String(length=80), nullable=False),
        sa.Column(
            "tipo",
            sa.Enum(
                "digital",
                "efectivo",
                name="tipodecuenta",
                native_enum=False,
                length=20,
                schema="app",
            ),
            nullable=False,
        ),
        sa.Column("saldo_inicial", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("fecha_saldo_inicial", sa.Date(), nullable=False),
        sa.Column(
            "fecha_creacion",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        schema="app",
    )
    op.create_index(
        op.f("ix_app_cuenta_usuario_id"), "cuenta", ["usuario_id"], unique=False, schema="app"
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_app_cuenta_usuario_id"), table_name="cuenta", schema="app")
    op.drop_table("cuenta", schema="app")
