"""categorias

Revision ID: 0002_categorias
Revises: 0001_cuentas
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002_categorias"
down_revision: str | None = "0001_cuentas"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "categoria",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("usuario_id", sa.Uuid(), nullable=False),
        sa.Column("nombre", sa.String(length=60), nullable=False),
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
        op.f("ix_app_categoria_usuario_id"),
        "categoria",
        ["usuario_id"],
        unique=False,
        schema="app",
    )
    # Nombre único por usuario y tipo, sin distinguir mayúsculas de minúsculas.
    op.create_index(
        "uq_categoria_usuario_tipo_nombre",
        "categoria",
        ["usuario_id", "tipo", sa.literal_column("lower(nombre)")],
        unique=True,
        schema="app",
    )


def downgrade() -> None:
    op.drop_index("uq_categoria_usuario_tipo_nombre", table_name="categoria", schema="app")
    op.drop_index(op.f("ix_app_categoria_usuario_id"), table_name="categoria", schema="app")
    op.drop_table("categoria", schema="app")
