"""se retira Presupuesto: Bolsillo cubre el mismo control (ADR-0008)

Revision ID: 0015_sin_presupuestos
Revises: 0014_arrastre_calculado

Borra tablas: se puede porque los presupuestos aún no están en producción.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0015_sin_presupuestos"
down_revision: str | None = "0014_arrastre_calculado"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.drop_table("limite_de_presupuesto", schema="app")
    op.drop_table("presupuesto", schema="app")


def downgrade() -> None:
    # Vuelven vacías, como las creó 0006_presupuestos.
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
