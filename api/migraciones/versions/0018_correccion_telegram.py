"""borradores del bot de Telegram que editan un movimiento ya registrado

Revision ID: 0018_correccion_telegram
Revises: 0017_bot_telegram

En una edición, un campo nulo es uno que no cambia: por eso la descripción pasa a admitirlo.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0018_correccion_telegram"
down_revision: str | None = "0017_bot_telegram"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "borrador_telegram",
        sa.Column("es_edicion", sa.Boolean(), server_default=sa.false(), nullable=False),
        schema="app",
    )
    op.alter_column(
        "borrador_telegram", "descripcion", nullable=True, server_default=None, schema="app"
    )


def downgrade() -> None:
    # Sin la columna, una edición se confundiría con una propuesta nueva.
    op.execute("DELETE FROM app.borrador_telegram WHERE es_edicion")
    op.alter_column(
        "borrador_telegram", "descripcion", nullable=False, server_default="", schema="app"
    )
    op.drop_column("borrador_telegram", "es_edicion", schema="app")
