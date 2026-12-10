from collections.abc import Sequence
from datetime import date
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, status
from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
)
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from cuentas_claras_api.auth import Usuario, UsuarioActual
from cuentas_claras_api.db import Sesion
from cuentas_claras_api.esquemas import ColorElegido, ColorLeido, Descripcion, Monto
from cuentas_claras_api.modelos import COLOR_POR_DEFECTO, Abono, MetaDeAhorro
from cuentas_claras_api.propios import propio

router = APIRouter(prefix="/metas", tags=["metas"])

Nombre = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]


def _distinto_de_cero(valor: Decimal) -> Decimal:
    if valor == 0:
        raise ValueError("El monto no puede ser cero")
    return valor


def _exigir_no_nulo(valor: object) -> object:
    if valor is None:
        raise ValueError("No puede ser nulo")
    return valor


MontoDeAbono = Annotated[
    Decimal,
    Field(max_digits=14, decimal_places=2),
    AfterValidator(_distinto_de_cero),
]


class MetaNueva(BaseModel):
    nombre: Nombre
    monto_objetivo: Monto
    fecha_objetivo: date | None = None
    color: ColorElegido = COLOR_POR_DEFECTO


class MetaEditada(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nombre: Nombre | None = None
    monto_objetivo: Monto | None = None
    fecha_objetivo: date | None = None
    color: ColorElegido | None = None

    @field_validator("nombre", "monto_objetivo", "color", mode="after")
    @classmethod
    def _sin_nulos(cls, valor: object) -> object:
        return _exigir_no_nulo(valor)


class AbonoNuevo(BaseModel):
    monto: MontoDeAbono
    fecha: date
    nota: Descripcion = ""


class AbonoEditado(BaseModel):
    model_config = ConfigDict(extra="forbid")

    monto: MontoDeAbono | None = None
    fecha: date | None = None
    nota: Descripcion | None = None

    @field_validator("monto", "fecha", "nota", mode="after")
    @classmethod
    def _sin_nulos(cls, valor: object) -> object:
        return _exigir_no_nulo(valor)


class AbonoLeido(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    monto: Decimal
    fecha: date
    nota: str


class MetaLeida(BaseModel):
    id: UUID
    nombre: str
    monto_objetivo: Decimal
    fecha_objetivo: date | None
    color: ColorLeido
    avance: Decimal
    porcentaje: int


class MetaDetalle(MetaLeida):
    abonos: list[AbonoLeido]


def _meta_del_usuario(
    sesion: Session, usuario: Usuario, meta_id: UUID, *, bloquear: bool = False
) -> MetaDeAhorro:
    """La `MetaDeAhorro` pedida, o 404 si no existe o es de otro usuario."""
    return propio(
        sesion,
        MetaDeAhorro,
        usuario,
        meta_id,
        "La meta de ahorro no existe",
        bloquear=bloquear,
    )


def _abono_de_la_meta(sesion: Session, usuario: Usuario, meta_id: UUID, abono_id: UUID) -> Abono:
    """El `Abono` pedido si pertenece a esa `MetaDeAhorro` y al usuario; si no, 404."""
    abono = sesion.get(Abono, abono_id)
    if abono is None or abono.usuario_id != usuario.id or abono.meta_id != meta_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "El abono no existe")
    return abono


def _avances(sesion: Session, meta_ids: Sequence[UUID]) -> dict[UUID, Decimal]:
    if not meta_ids:
        return {}
    filas = sesion.execute(
        select(Abono.meta_id, func.sum(Abono.monto))
        .where(Abono.meta_id.in_(meta_ids))
        .group_by(Abono.meta_id)
    )
    return {meta_id: total for meta_id, total in filas if total is not None}


def _avance_de(sesion: Session, meta_id: UUID) -> Decimal:
    total = sesion.scalar(select(func.sum(Abono.monto)).where(Abono.meta_id == meta_id))
    return Decimal("0.00") if total is None else total


def _verificar_avance(sesion: Session, meta_id: UUID, delta: Decimal) -> None:
    if _avance_de(sesion, meta_id) + delta < 0:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "El avance de la meta no puede quedar negativo",
        )


def _meta_leida(meta: MetaDeAhorro, avance: Decimal) -> MetaLeida:
    return MetaLeida(
        id=meta.id,
        nombre=meta.nombre,
        monto_objetivo=meta.monto_objetivo,
        fecha_objetivo=meta.fecha_objetivo,
        color=meta.color,
        avance=avance,
        porcentaje=int(avance * 100 // meta.monto_objetivo),
    )


@router.post("", status_code=status.HTTP_201_CREATED)
def crear_meta(datos: MetaNueva, usuario: UsuarioActual, sesion: Sesion) -> MetaLeida:
    """Crea una `MetaDeAhorro` del usuario, sin `Abono`s todavía."""
    meta = MetaDeAhorro(usuario_id=usuario.id, **datos.model_dump())
    sesion.add(meta)
    sesion.commit()
    return _meta_leida(meta, Decimal("0.00"))


@router.get("")
def listar_metas(usuario: UsuarioActual, sesion: Sesion) -> list[MetaLeida]:
    """Las `MetaDeAhorro` del usuario, de la más antigua a la más reciente."""
    metas = sesion.scalars(
        select(MetaDeAhorro)
        .where(MetaDeAhorro.usuario_id == usuario.id)
        .order_by(MetaDeAhorro.fecha_creacion, MetaDeAhorro.id)
    ).all()
    avances = _avances(sesion, [m.id for m in metas])
    return [_meta_leida(m, avances.get(m.id, Decimal("0.00"))) for m in metas]


@router.get("/{meta_id}")
def leer_meta(meta_id: UUID, usuario: UsuarioActual, sesion: Sesion) -> MetaDetalle:
    """Una `MetaDeAhorro` del usuario con sus `Abono`s, del más reciente al más antiguo."""
    meta = _meta_del_usuario(sesion, usuario, meta_id)
    abonos = sesion.scalars(
        select(Abono)
        .where(Abono.meta_id == meta.id)
        .order_by(Abono.fecha.desc(), Abono.fecha_creacion.desc(), Abono.id.desc())
    ).all()
    avance = sum((a.monto for a in abonos), Decimal("0.00"))
    return MetaDetalle(
        **_meta_leida(meta, avance).model_dump(),
        abonos=[AbonoLeido.model_validate(a) for a in abonos],
    )


@router.patch("/{meta_id}")
def editar_meta(
    meta_id: UUID, datos: MetaEditada, usuario: UsuarioActual, sesion: Sesion
) -> MetaLeida:
    """Cambia los campos enviados de una `MetaDeAhorro`; `fecha_objetivo: null` quita la fecha."""
    meta = _meta_del_usuario(sesion, usuario, meta_id)
    for campo in datos.model_fields_set:
        setattr(meta, campo, getattr(datos, campo))
    sesion.commit()
    return _meta_leida(meta, _avance_de(sesion, meta.id))


@router.delete("/{meta_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_meta(meta_id: UUID, usuario: UsuarioActual, sesion: Sesion) -> None:
    """Elimina una `MetaDeAhorro` y todos sus `Abono`s."""
    sesion.delete(_meta_del_usuario(sesion, usuario, meta_id))
    sesion.commit()


@router.post("/{meta_id}/abonos", status_code=status.HTTP_201_CREATED, response_model=AbonoLeido)
def crear_abono(meta_id: UUID, datos: AbonoNuevo, usuario: UsuarioActual, sesion: Sesion) -> Abono:
    """Registra un `Abono` (o retiro negativo) en una `MetaDeAhorro` del usuario."""
    meta = _meta_del_usuario(sesion, usuario, meta_id, bloquear=True)
    _verificar_avance(sesion, meta.id, datos.monto)
    abono = Abono(usuario_id=usuario.id, meta_id=meta.id, **datos.model_dump())
    sesion.add(abono)
    sesion.commit()
    return abono


@router.patch("/{meta_id}/abonos/{abono_id}", response_model=AbonoLeido)
def editar_abono(
    meta_id: UUID,
    abono_id: UUID,
    datos: AbonoEditado,
    usuario: UsuarioActual,
    sesion: Sesion,
) -> Abono:
    """Cambia los campos enviados de un `Abono`; ninguno puede quedar en nulo."""
    meta = _meta_del_usuario(sesion, usuario, meta_id, bloquear=True)
    abono = _abono_de_la_meta(sesion, usuario, meta.id, abono_id)
    if datos.monto is not None:
        _verificar_avance(sesion, meta.id, datos.monto - abono.monto)
    for campo in datos.model_fields_set:
        setattr(abono, campo, getattr(datos, campo))
    sesion.commit()
    return abono


@router.delete("/{meta_id}/abonos/{abono_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_abono(meta_id: UUID, abono_id: UUID, usuario: UsuarioActual, sesion: Sesion) -> None:
    """Elimina un `Abono` si la meta no queda con avance negativo."""
    meta = _meta_del_usuario(sesion, usuario, meta_id, bloquear=True)
    abono = _abono_de_la_meta(sesion, usuario, meta.id, abono_id)
    _verificar_avance(sesion, meta.id, -abono.monto)
    sesion.delete(abono)
    sesion.commit()
