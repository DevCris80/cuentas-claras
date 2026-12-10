"""el arrastre de un ciclo se calcula en vez de guardarse

Revision ID: 0014_arrastre_calculado
Revises: 0013_corte_atendido

Quita una columna: se puede porque los bolsillos aún no están en producción.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0014_arrastre_calculado"
down_revision: str | None = "0013_corte_atendido"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "ciclo",
        sa.Column("arrastra", sa.Boolean(), server_default=sa.false(), nullable=False),
        schema="app",
    )
    op.execute("UPDATE app.ciclo SET arrastra = arrastre <> 0")
    op.drop_column("ciclo", "arrastre", schema="app")


def downgrade() -> None:
    # Los montos arrastrados no se recuperan: quedan en cero.
    op.add_column(
        "ciclo",
        sa.Column("arrastre", sa.Numeric(14, 2), server_default="0", nullable=False),
        schema="app",
    )
    op.drop_column("ciclo", "arrastra", schema="app")
