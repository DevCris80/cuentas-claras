"""vínculo opcional de un movimiento a un bolsillo

Revision ID: 0011_movimiento_bolsillo
Revises: 0009_bolsillos

Aditiva: solo agrega una columna nula.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0011_movimiento_bolsillo"
down_revision: str | None = "0009_bolsillos"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("movimiento", sa.Column("bolsillo_id", sa.Uuid(), nullable=True), schema="app")
    op.create_foreign_key(
        "movimiento_bolsillo_id_fkey",
        "movimiento",
        "bolsillo",
        ["bolsillo_id"],
        ["id"],
        source_schema="app",
        referent_schema="app",
        ondelete="SET NULL",
    )
    op.create_index(
        op.f("ix_app_movimiento_bolsillo_id"), "movimiento", ["bolsillo_id"], schema="app"
    )


def downgrade() -> None:
    op.drop_column("movimiento", "bolsillo_id", schema="app")
