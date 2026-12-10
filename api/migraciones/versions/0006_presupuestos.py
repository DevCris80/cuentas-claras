"""presupuestos y su historial de límites por mes

Revision ID: 0006_presupuestos
Revises: 0005_color_e_icono

Aditiva: solo crea tablas.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0006_presupuestos"
down_revision: str | None = "0005_color_e_icono"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "presupuesto",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("usuario_id", sa.Uuid(), nullable=False),
        sa.Column("categoria_id", sa.Uuid(), nullable=False),
        sa.Column(
            "fecha_creacion",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["categoria_id"], ["app.categoria.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("usuario_id", "categoria_id", name="uq_presupuesto_usuario_categoria"),
        schema="app",
    )
    op.create_index(
        op.f("ix_app_presupuesto_categoria_id"), "presupuesto", ["categoria_id"], schema="app"
    )
    op.create_index(
        op.f("ix_app_presupuesto_usuario_id"), "presupuesto", ["usuario_id"], schema="app"
    )
    op.create_table(
        "limite_de_presupuesto",
        sa.Column("presupuesto_id", sa.Uuid(), nullable=False),
        sa.Column("mes", sa.Date(), nullable=False),
        sa.Column("usuario_id", sa.Uuid(), nullable=False),
        sa.Column("limite", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.CheckConstraint("limite > 0", name="ck_limite_de_presupuesto_positivo"),
        sa.ForeignKeyConstraint(["presupuesto_id"], ["app.presupuesto.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("presupuesto_id", "mes"),
        schema="app",
    )
    op.create_index(
        op.f("ix_app_limite_de_presupuesto_usuario_id"),
        "limite_de_presupuesto",
        ["usuario_id"],
        schema="app",
    )


def downgrade() -> None:
    op.drop_table("limite_de_presupuesto", schema="app")
    op.drop_table("presupuesto", schema="app")
