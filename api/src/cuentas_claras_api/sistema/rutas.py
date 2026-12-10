from fastapi import APIRouter
from sqlalchemy import text

from cuentas_claras_api.auth import UsuarioActual
from cuentas_claras_api.db import Sesion
from cuentas_claras_api.sistema.respuestas import Salud, Yo

router = APIRouter()


@router.get("/salud", tags=["salud"])
def leer_salud(sesion: Sesion) -> Salud:
    """Comprueba que la API está viva y llega a la base de datos. No requiere sesión."""
    sesion.execute(text("SELECT 1"))
    return Salud(estado="ok")


@router.get("/yo", tags=["sesión"])
def leer_yo(usuario: UsuarioActual) -> Yo:
    """El `Usuario` de la sesión actual."""
    return Yo(id=usuario.id, email=usuario.email)
