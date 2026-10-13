from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy import text

from cuentas_claras_api.db import Sesion

router = APIRouter(tags=["salud"])


class Salud(BaseModel):
    estado: Literal["ok"]


@router.get("/salud")
def leer_salud(sesion: Sesion) -> Salud:
    """Comprueba que la API está viva y llega a la base de datos. No requiere sesión."""
    sesion.execute(text("SELECT 1"))
    return Salud(estado="ok")
