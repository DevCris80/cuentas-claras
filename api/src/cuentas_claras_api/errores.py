"""Errores de validación (422) en español.

FastAPI y Pydantic los redactan en inglés; la pantalla muestra el `msg` tal cual, así
que aquí se reescribe conservando la forma estándar del cuerpo (`detail: [{type, loc, msg}]`).
"""

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from fastapi import HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

# Cómo se le nombra al usuario un campo cuyo nombre técnico no se lee bien.
_NOMBRES = {
    "descripcion": "descripción",
    "categoria_id": "categoría",
    "cuenta_id": "cuenta",
    "cuenta_origen_id": "cuenta origen",
    "cuenta_destino_id": "cuenta destino",
    "saldo_inicial": "saldo inicial",
    "fecha_saldo_inicial": "fecha de corte",
    "icono": "ícono",
    "limite": "límite",
}


def _mensaje(tipo: str, campo: str | None, contexto: dict[str, Any]) -> str:
    if campo is None:
        return "La petición no es válida"
    c = f"«{_NOMBRES.get(campo, campo.replace('_', ' '))}»"
    if tipo == "missing":
        return f"Falta {c}"
    if tipo == "extra_forbidden":
        return f"{c} no se puede cambiar"
    if tipo == "string_too_short":
        return f"{c} no puede estar vacío"
    if tipo == "string_too_long":
        return f"{c} no puede tener más de {contexto['max_length']} caracteres"
    # Listar los doce colores o los dieciséis íconos no le dice nada útil a quien usa la app.
    if tipo == "string_pattern_mismatch" and campo == "color":
        return f"{c} no es un color de la paleta"
    if tipo == "enum" and campo == "icono":
        return f"{c} no es uno de los íconos disponibles"
    if tipo == "enum":
        return f"{c} debe ser {str(contexto['expected']).replace(' or ', ' o ')}"
    if tipo == "greater_than":
        return f"{c} debe ser mayor que {contexto['gt']}"
    if tipo in ("decimal_max_digits", "decimal_whole_digits"):
        return f"{c} es un monto demasiado grande"
    if tipo == "decimal_max_places":
        return f"{c} no puede tener más de {contexto['decimal_places']} decimales"
    if tipo.startswith("decimal"):
        return f"{c} no es un número válido"
    if tipo.startswith("date"):
        return f"{c} no es una fecha válida"
    if tipo.startswith("uuid"):
        return f"{c} no es un identificador válido"
    if tipo == "value_error" and "error" in contexto:
        return str(contexto["error"])
    return f"{c} no es válido"


async def validacion_en_espanol(_: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, RequestValidationError)
    detalle = []
    for e in error.errors():
        # `loc` es ("body" | "query" | "path", campo, ...): el campo es lo que el usuario llenó.
        campo = next((str(parte) for parte in e["loc"][1:2]), None)
        detalle.append(
            {
                "type": e["type"],
                "loc": list(e["loc"]),
                "msg": _mensaje(e["type"], campo, e.get("ctx") or {}),
            }
        )
    return JSONResponse({"detail": detalle}, status_code=status.HTTP_422_UNPROCESSABLE_CONTENT)


@contextmanager
def conflicto_si_repite(sesion: Session, restriccion: str, mensaje: str) -> Iterator[None]:
    """409 con `mensaje` si lo que se guarda dentro choca con la restricción única `restriccion`."""
    try:
        yield
    except IntegrityError as error:
        sesion.rollback()
        diagnostico = getattr(error.orig, "diag", None)
        if getattr(diagnostico, "constraint_name", None) != restriccion:
            raise
        raise HTTPException(status.HTTP_409_CONFLICT, mensaje) from error
