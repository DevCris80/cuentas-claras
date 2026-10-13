"""Verificación del JWT de Supabase Auth (ADR-0002).

El frontend inicia sesión directo contra Supabase Auth; aquí solo se comprueba la
firma del token contra las claves públicas (JWKS) del proyecto.
"""

from dataclasses import dataclass
from functools import lru_cache
from typing import Annotated
from uuid import UUID

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from cuentas_claras_api.config import get_settings

_bearer = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class Usuario:
    """El `Usuario` autenticado. Su `id` es el `usuario_id` de todas las tablas de negocio."""

    id: UUID
    email: str | None


@lru_cache
def _emisor() -> str:
    return f"{get_settings().supabase_url}/auth/v1"


@lru_cache
def _claves_publicas() -> jwt.PyJWKClient:
    return jwt.PyJWKClient(f"{_emisor()}/.well-known/jwks.json", cache_keys=True)


def get_usuario(
    credenciales: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> Usuario:
    no_autenticado = HTTPException(
        status.HTTP_401_UNAUTHORIZED,
        "Sesión ausente o inválida",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credenciales is None:
        raise no_autenticado
    token = credenciales.credentials
    try:
        clave = _claves_publicas().get_signing_key_from_jwt(token)
        datos = jwt.decode(
            token,
            clave.key,
            algorithms=["ES256", "RS256"],
            audience="authenticated",
            issuer=_emisor(),
            options={"require": ["exp", "sub"]},
        )
        return Usuario(id=UUID(datos["sub"]), email=datos.get("email"))
    except jwt.PyJWKClientConnectionError as error:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "No se pudo contactar a Supabase Auth"
        ) from error
    except (jwt.PyJWTError, ValueError) as error:
        raise no_autenticado from error


UsuarioActual = Annotated[Usuario, Depends(get_usuario)]
