"""Lecturas y altas de `Bolsillo`s que usan varias rutas."""

from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.orm import Session

from cuentas_claras_api.bolsillos.tablas import Ciclo


def ciclo_actual(sesion: Session, bolsillo_id: UUID) -> Ciclo:
    return sesion.scalars(
        sa.select(Ciclo).where(Ciclo.bolsillo_id == bolsillo_id, Ciclo.fecha_cierre.is_(None))
    ).one()
