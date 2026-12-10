"""metas de ahorro y sus abonos

Revision ID: 0008_metas_de_ahorro
Revises: 0007_categorias_iniciales

Aditiva: solo crea tablas.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0008_metas_de_ahorro"
down_revision: str | None = "0007_categorias_iniciales"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "meta_de_ahorro",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("usuario_id", sa.Uuid(), nullable=False),
        sa.Column("nombre", sa.String(length=80), nullable=False),
        sa.Column("monto_objetivo", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("fecha_objetivo", sa.Date(), nullable=True),
        sa.Column("color", sa.String(length=20), server_default="pizarra", nullable=False),
        sa.Column(
            "fecha_creacion",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("monto_objetivo > 0", name="ck_meta_de_ahorro_monto_positivo"),
        sa.PrimaryKeyConstraint("id"),
        schema="app",
    )
    op.create_index(
        op.f("ix_app_meta_de_ahorro_usuario_id"),
        "meta_de_ahorro",
        ["usuario_id"],
        schema="app",
    )
    op.create_table(
        "abono",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("usuario_id", sa.Uuid(), nullable=False),
        sa.Column("meta_id", sa.Uuid(), nullable=False),
        sa.Column("monto", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("fecha", sa.Date(), nullable=False),
        sa.Column("nota", sa.String(length=200), nullable=False),
        sa.Column(
            "fecha_creacion",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("monto <> 0", name="ck_abono_monto_distinto_de_cero"),
        sa.ForeignKeyConstraint(["meta_id"], ["app.meta_de_ahorro.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        schema="app",
    )
    op.create_index(op.f("ix_app_abono_meta_id"), "abono", ["meta_id"], schema="app")
    op.create_index(op.f("ix_app_abono_usuario_id"), "abono", ["usuario_id"], schema="app")


def downgrade() -> None:
    op.drop_table("abono", schema="app")
    op.drop_table("meta_de_ahorro", schema="app")
