"""marca de categorías predefinidas ya creadas

Revision ID: 0007_categorias_iniciales
Revises: 0006_presupuestos

Aditiva: solo crea una tabla.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0007_categorias_iniciales"
down_revision: str | None = "0006_presupuestos"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "categorias_iniciales",
        sa.Column("usuario_id", sa.Uuid(), nullable=False),
        sa.Column(
            "fecha_creacion",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("usuario_id"),
        schema="app",
    )


def downgrade() -> None:
    op.drop_table("categorias_iniciales", schema="app")
