"""Lo que la API le devuelve a la app sobre la salud de la API y la sesión, en JSON."""

from typing import Literal
from uuid import UUID

from pydantic import BaseModel


class Salud(BaseModel):
    estado: Literal["ok"]


class Yo(BaseModel):
    id: UUID
    email: str | None
