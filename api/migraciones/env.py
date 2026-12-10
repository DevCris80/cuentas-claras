"""Alembic es el único dueño de las tablas de negocio (esquema `app`).

La URL sale de la misma configuración que usa la API (`DATABASE_URL`).
"""

from alembic import context
from sqlalchemy import create_engine, text

# Importar cada `tablas.py` registra sus tablas en Base.metadata: una que falte aquí,
# la autogeneración de migraciones la daría por borrada.
from cuentas_claras_api.bolsillos import tablas as _bolsillos  # noqa: F401
from cuentas_claras_api.categorias import tablas as _categorias  # noqa: F401
from cuentas_claras_api.config import get_settings
from cuentas_claras_api.cuentas import tablas as _cuentas  # noqa: F401
from cuentas_claras_api.db import ESQUEMA, Base
from cuentas_claras_api.deudas import tablas as _deudas  # noqa: F401
from cuentas_claras_api.metas import tablas as _metas  # noqa: F401
from cuentas_claras_api.movimientos import tablas as _movimientos  # noqa: F401
from cuentas_claras_api.presupuestos import tablas as _presupuestos  # noqa: F401
from cuentas_claras_api.transferencias import tablas as _transferencias  # noqa: F401


def _solo_nuestro_esquema(nombre, tipo, padres) -> bool:
    # Supabase trae sus propios esquemas (auth, storage, ...): Alembic no los toca.
    return tipo != "schema" or nombre == ESQUEMA


def run_migrations() -> None:
    engine = create_engine(get_settings().database_url)
    with engine.connect() as conexion:
        conexion.execute(text(f'CREATE SCHEMA IF NOT EXISTS "{ESQUEMA}"'))
        conexion.commit()
        context.configure(
            connection=conexion,
            target_metadata=Base.metadata,
            version_table_schema=ESQUEMA,
            include_schemas=True,
            include_name=_solo_nuestro_esquema,
        )
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


run_migrations()
