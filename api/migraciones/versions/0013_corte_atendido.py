"""último corte de una tarjeta cuya cuota de manejo ya se atendió

Revision ID: 0013_corte_atendido
Revises: 0012_recarga_movimiento

Aditiva: solo agrega una columna nula.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0013_corte_atendido"
down_revision: str | None = "0012_recarga_movimiento"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "deuda", sa.Column("ultimo_corte_atendido", sa.Date(), nullable=True), schema="app"
    )


def downgrade() -> None:
    op.drop_column("deuda", "ultimo_corte_atendido", schema="app")
