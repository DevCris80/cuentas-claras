from collections.abc import Iterator
from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from sqlalchemy import Engine, MetaData, create_engine
from sqlalchemy.orm import DeclarativeBase, Session

from cuentas_claras_api.config import get_settings

# Las tablas de negocio viven en su propio esquema, no en `public`: Supabase expone
# `public` por su API autogenerada (PostgREST) y aquí la única API es FastAPI (ADR-0002).
ESQUEMA = "app"


class Base(DeclarativeBase):
    metadata = MetaData(schema=ESQUEMA)


@lru_cache
def get_engine() -> Engine:
    return create_engine(get_settings().database_url, pool_pre_ping=True)


def get_sesion() -> Iterator[Session]:
    with Session(get_engine()) as sesion:
        yield sesion


Sesion = Annotated[Session, Depends(get_sesion)]
