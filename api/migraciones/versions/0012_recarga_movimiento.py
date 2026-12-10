"""vínculo opcional de una recarga con el ingreso que la originó

Revision ID: 0012_recarga_movimiento
Revises: 0011_movimiento_bolsillo

Aditiva: solo agrega una columna nula.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0012_recarga_movimiento"
down_revision: str | None = "0011_movimiento_bolsillo"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("recarga", sa.Column("movimiento_id", sa.Uuid(), nullable=True), schema="app")
    op.create_foreign_key(
        "recarga_movimiento_id_fkey",
        "recarga",
        "movimiento",
        ["movimiento_id"],
        ["id"],
        source_schema="app",
        referent_schema="app",
        ondelete="CASCADE",
    )
    op.create_index(
        op.f("ix_app_recarga_movimiento_id"),
        "recarga",
        ["movimiento_id"],
        unique=True,
        schema="app",
    )


def downgrade() -> None:
    op.drop_column("recarga", "movimiento_id", schema="app")
