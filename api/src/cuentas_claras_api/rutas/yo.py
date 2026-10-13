from uuid import UUID

from fastapi import APIRouter
from pydantic import BaseModel

from cuentas_claras_api.auth import UsuarioActual

router = APIRouter(tags=["sesión"])


class Yo(BaseModel):
    id: UUID
    email: str | None


@router.get("/yo")
def leer_yo(usuario: UsuarioActual) -> Yo:
    """El `Usuario` de la sesión actual."""
    return Yo(id=usuario.id, email=usuario.email)
