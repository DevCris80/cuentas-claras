"""el monto objetivo de una meta de ahorro es opcional: ahorro sin meta

Revision ID: 0016_ahorro_sin_meta
Revises: 0015_sin_presupuestos

Aditiva: solo relaja una columna.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0016_ahorro_sin_meta"
down_revision: str | None = "0015_sin_presupuestos"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.alter_column("meta_de_ahorro", "monto_objetivo", nullable=True, schema="app")


def downgrade() -> None:
    # Falla si ya hay ahorros sin meta: hay que darles monto o borrarlos antes.
    op.alter_column("meta_de_ahorro", "monto_objetivo", nullable=False, schema="app")
