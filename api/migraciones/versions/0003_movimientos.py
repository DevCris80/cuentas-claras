"""movimientos

Revision ID: 0003_movimientos
Revises: 0002_categorias
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003_movimientos"
down_revision: str | None = "0002_categorias"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "movimiento",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("usuario_id", sa.Uuid(), nullable=False),
        sa.Column("cuenta_id", sa.Uuid(), nullable=False),
        sa.Column("categoria_id", sa.Uuid(), nullable=False),
        sa.Column(
            "tipo",
            sa.Enum(
                "ingreso",
                "gasto",
                name="tipodecategoria",
                native_enum=False,
                length=20,
                schema="app",
            ),
            nullable=False,
        ),
        sa.Column("monto", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("fecha", sa.Date(), nullable=False),
        sa.Column("descripcion", sa.String(length=200), nullable=False),
        sa.Column(
            "fecha_creacion",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("monto > 0", name="ck_movimiento_monto_positivo"),
        sa.ForeignKeyConstraint(["categoria_id"], ["app.categoria.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["cuenta_id"], ["app.cuenta.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        schema="app",
    )
    op.create_index(
        op.f("ix_app_movimiento_categoria_id"),
        "movimiento",
        ["categoria_id"],
        unique=False,
        schema="app",
    )
    op.create_index(
        op.f("ix_app_movimiento_cuenta_id"), "movimiento", ["cuenta_id"], unique=False, schema="app"
    )
    op.create_index(
        op.f("ix_app_movimiento_usuario_id"),
        "movimiento",
        ["usuario_id"],
        unique=False,
        schema="app",
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_app_movimiento_usuario_id"), table_name="movimiento", schema="app")
    op.drop_index(op.f("ix_app_movimiento_cuenta_id"), table_name="movimiento", schema="app")
    op.drop_index(op.f("ix_app_movimiento_categoria_id"), table_name="movimiento", schema="app")
    op.drop_table("movimiento", schema="app")
