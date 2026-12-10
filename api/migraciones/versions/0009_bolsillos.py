"""bolsillos, sus cuentas sugeridas, ciclos y recargas

Revision ID: 0009_bolsillos
Revises: 0008_metas_de_ahorro

Aditiva: solo crea tablas.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0009_bolsillos"
down_revision: str | None = "0008_metas_de_ahorro"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _fecha_creacion() -> sa.Column:
    return sa.Column(
        "fecha_creacion",
        sa.DateTime(timezone=True),
        server_default=sa.text("now()"),
        nullable=False,
    )


def _indice(tabla: str, columna: str) -> None:
    op.create_index(op.f(f"ix_app_{tabla}_{columna}"), tabla, [columna], schema="app")


def upgrade() -> None:
    op.create_table(
        "bolsillo",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("usuario_id", sa.Uuid(), nullable=False),
        sa.Column("categoria_id", sa.Uuid(), nullable=False),
        sa.Column("nombre", sa.String(length=80), nullable=False),
        sa.Column("color", sa.String(length=20), server_default="pizarra", nullable=False),
        _fecha_creacion(),
        sa.ForeignKeyConstraint(["categoria_id"], ["app.categoria.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        schema="app",
    )
    _indice("bolsillo", "usuario_id")
    _indice("bolsillo", "categoria_id")
    op.create_table(
        "cuenta_sugerida",
        sa.Column("bolsillo_id", sa.Uuid(), nullable=False),
        sa.Column("cuenta_id", sa.Uuid(), nullable=False),
        sa.Column("usuario_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(["bolsillo_id"], ["app.bolsillo.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["cuenta_id"], ["app.cuenta.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("bolsillo_id", "cuenta_id"),
        schema="app",
    )
    _indice("cuenta_sugerida", "usuario_id")
    _indice("cuenta_sugerida", "cuenta_id")
    op.create_table(
        "ciclo",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("usuario_id", sa.Uuid(), nullable=False),
        sa.Column("bolsillo_id", sa.Uuid(), nullable=False),
        sa.Column("fecha_inicio", sa.Date(), nullable=False),
        sa.Column("fecha_cierre", sa.Date(), nullable=True),
        sa.Column("arrastre", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.ForeignKeyConstraint(["bolsillo_id"], ["app.bolsillo.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        schema="app",
    )
    _indice("ciclo", "usuario_id")
    _indice("ciclo", "bolsillo_id")
    op.create_index(
        "uq_ciclo_abierto_por_bolsillo",
        "ciclo",
        ["bolsillo_id"],
        unique=True,
        schema="app",
        postgresql_where=sa.text("fecha_cierre IS NULL"),
    )
    op.create_table(
        "recarga",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("usuario_id", sa.Uuid(), nullable=False),
        sa.Column("ciclo_id", sa.Uuid(), nullable=False),
        sa.Column("monto", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("fecha", sa.Date(), nullable=False),
        _fecha_creacion(),
        sa.CheckConstraint("monto > 0", name="ck_recarga_monto_positivo"),
        sa.ForeignKeyConstraint(["ciclo_id"], ["app.ciclo.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        schema="app",
    )
    _indice("recarga", "usuario_id")
    _indice("recarga", "ciclo_id")


def downgrade() -> None:
    op.drop_table("recarga", schema="app")
    op.drop_table("ciclo", schema="app")
    op.drop_table("cuenta_sugerida", schema="app")
    op.drop_table("bolsillo", schema="app")
