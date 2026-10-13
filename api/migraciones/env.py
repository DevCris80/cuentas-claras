"""Alembic es el único dueño de las tablas de negocio (esquema `app`).

La URL sale de la misma configuración que usa la API (`DATABASE_URL`).
"""

from alembic import context
from sqlalchemy import create_engine, text

from cuentas_claras_api import modelos  # noqa: F401  (registra las tablas en Base.metadata)
from cuentas_claras_api.config import get_settings
from cuentas_claras_api.db import ESQUEMA, Base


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
