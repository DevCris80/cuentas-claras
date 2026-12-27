"""bot de Telegram: vínculo, códigos, actualizaciones, borradores y topes de uso

Revision ID: 0017_bot_telegram
Revises: 0016_ahorro_sin_meta

Aditiva: solo crea tablas, así que la API anterior sigue funcionando durante el despliegue.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0017_bot_telegram"
down_revision: str | None = "0016_ahorro_sin_meta"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _fecha(nombre: str) -> sa.Column:
    return sa.Column(
        nombre, sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
    )


def upgrade() -> None:
    op.create_table(
        "vinculo_telegram",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("usuario_id", sa.Uuid(), nullable=False),
        sa.Column("chat_id", sa.BigInteger(), nullable=False),
        _fecha("fecha_creacion"),
        sa.UniqueConstraint("usuario_id", name="uq_vinculo_telegram_usuario_id"),
        sa.UniqueConstraint("chat_id", name="uq_vinculo_telegram_chat_id"),
        schema="app",
    )

    op.create_table(
        "codigo_vinculacion_telegram",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("usuario_id", sa.Uuid(), nullable=False),
        sa.Column("codigo_hash", sa.String(64), nullable=False),
        sa.Column("expira_en", sa.DateTime(timezone=True), nullable=False),
        sa.Column("usado_en", sa.DateTime(timezone=True), nullable=True),
        _fecha("fecha_creacion"),
        sa.UniqueConstraint("codigo_hash", name="uq_codigo_vinculacion_telegram_codigo_hash"),
        schema="app",
    )
    op.create_index(
        "ix_app_codigo_vinculacion_telegram_usuario_id",
        "codigo_vinculacion_telegram",
        ["usuario_id"],
        schema="app",
    )

    op.create_table(
        "actualizacion_telegram",
        sa.Column("update_id", sa.BigInteger(), primary_key=True, autoincrement=False),
        _fecha("fecha_creacion"),
        schema="app",
    )

    op.create_table(
        "borrador_telegram",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("usuario_id", sa.Uuid(), nullable=False),
        sa.Column("chat_id", sa.BigInteger(), nullable=False),
        sa.Column("estado", sa.String(20), nullable=False),
        sa.Column(
            "movimiento_id",
            sa.Uuid(),
            sa.ForeignKey("app.movimiento.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("tipo", sa.String(20), nullable=True),
        sa.Column("monto", sa.Numeric(14, 2), nullable=True),
        sa.Column(
            "cuenta_id",
            sa.Uuid(),
            sa.ForeignKey("app.cuenta.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "categoria_id",
            sa.Uuid(),
            sa.ForeignKey("app.categoria.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("fecha", sa.Date(), nullable=True),
        sa.Column("descripcion", sa.String(200), server_default="", nullable=False),
        sa.Column("campo_en_edicion", sa.String(20), nullable=True),
        sa.Column("mensaje_original", sa.String(500), server_default="", nullable=False),
        sa.Column("expira_en", sa.DateTime(timezone=True), nullable=False),
        _fecha("fecha_creacion"),
        _fecha("fecha_actualizacion"),
        schema="app",
    )
    op.create_index(
        "ix_app_borrador_telegram_chat_id", "borrador_telegram", ["chat_id"], schema="app"
    )

    op.create_table(
        "evento_limite_telegram",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("chat_id", sa.BigInteger(), nullable=False),
        sa.Column("tipo", sa.String(30), nullable=False),
        _fecha("fecha_creacion"),
        schema="app",
    )
    op.create_index(
        "ix_evento_limite_telegram_chat_tipo_fecha",
        "evento_limite_telegram",
        ["chat_id", "tipo", "fecha_creacion"],
        schema="app",
    )


def downgrade() -> None:
    # Borra los vínculos y borradores; los `Movimiento`s creados por el bot se conservan.
    # Los índices se van con sus tablas.
    for tabla in (
        "evento_limite_telegram",
        "borrador_telegram",
        "actualizacion_telegram",
        "codigo_vinculacion_telegram",
        "vinculo_telegram",
    ):
        op.drop_table(tabla, schema="app")
