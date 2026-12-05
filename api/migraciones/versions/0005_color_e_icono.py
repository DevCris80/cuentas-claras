"""color de cuentas y categorías, e ícono de categorías

Revision ID: 0005_color_e_icono
Revises: 0004_transferencias

Aditiva: columnas con valor por defecto en la base, así la API anterior sigue creando
Cuentas y Categorías mientras se despliega la nueva.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0005_color_e_icono"
down_revision: str | None = "0004_transferencias"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Copia de la paleta de hoy (`modelos.Color`): una migración no debe cambiar si el código cambia.
_PALETA = (
    "pizarra",
    "malva",
    "salvia",
    "terracota",
    "ocre",
    "lavanda",
    "ciruela",
    "musgo",
    "cielo",
    "durazno",
    "petroleo",
    "grafito",
)


def _repartir_colores(tabla: str) -> None:
    """Da a lo que ya existía un color de la paleta, en orden de creación y sin repetir
    mientras alcance: así las gráficas de Reportes no salen de un solo color."""
    paleta = ", ".join(f"'{c}'" for c in _PALETA)
    op.execute(
        f"""
        UPDATE app.{tabla} AS t
        SET color = (ARRAY[{paleta}])[1 + ((n.orden - 1) % {len(_PALETA)})]
        FROM (
            SELECT id, row_number() OVER (
                PARTITION BY usuario_id ORDER BY fecha_creacion, id
            ) AS orden
            FROM app.{tabla}
        ) AS n
        WHERE t.id = n.id
        """
    )


def upgrade() -> None:
    op.add_column(
        "cuenta",
        sa.Column("color", sa.String(length=20), server_default="pizarra", nullable=False),
        schema="app",
    )
    op.add_column(
        "categoria",
        sa.Column("color", sa.String(length=20), server_default="pizarra", nullable=False),
        schema="app",
    )
    op.add_column(
        "categoria",
        sa.Column("icono", sa.String(length=20), server_default="etiqueta", nullable=False),
        schema="app",
    )
    _repartir_colores("cuenta")
    _repartir_colores("categoria")


def downgrade() -> None:
    op.drop_column("categoria", "icono", schema="app")
    op.drop_column("categoria", "color", schema="app")
    op.drop_column("cuenta", "color", schema="app")
