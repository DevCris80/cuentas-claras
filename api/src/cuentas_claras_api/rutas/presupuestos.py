from datetime import date, timedelta
from decimal import Decimal
from enum import StrEnum
from typing import Annotated
from uuid import UUID

import sqlalchemy as sa
from fastapi import APIRouter, HTTPException, status
from pydantic import AfterValidator, BaseModel, ConfigDict
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from cuentas_claras_api.auth import Usuario, UsuarioActual
from cuentas_claras_api.db import Sesion
from cuentas_claras_api.esquemas import Monto
from cuentas_claras_api.modelos import (
    PRESUPUESTO_UNICO,
    Categoria,
    LimiteDePresupuesto,
    Movimiento,
    Presupuesto,
    TipoDeCategoria,
)
from cuentas_claras_api.propios import propio

router = APIRouter(prefix="/presupuestos", tags=["presupuestos"])

# Un mes se manda como cualquiera de sus días y se guarda como el día 1. Lo dice el cliente:
# el «mes en curso» es el del reloj del usuario, no el del servidor (en UTC).
Mes = Annotated[date, AfterValidator(lambda fecha: fecha.replace(day=1))]


class Estado(StrEnum):
    BIEN = "bien"
    CERCA = "cerca"
    EXCEDIDO = "excedido"


class PresupuestoNuevo(BaseModel):
    categoria_id: UUID
    limite: Monto
    mes: Mes


class PresupuestoEditado(BaseModel):
    # La `Categoría` no es editable: mandarla es un error.
    model_config = ConfigDict(extra="forbid")

    limite: Monto
    mes: Mes


class MesDePresupuesto(BaseModel):
    """Lo gastado en un mes frente al límite que regía en él."""

    mes: date
    limite: Decimal
    gastado: Decimal
    # Entero hacia abajo: 99,9 % se muestra como 99, no como un límite ya alcanzado.
    porcentaje: int
    estado: Estado


class PresupuestoLeido(MesDePresupuesto):
    id: UUID
    categoria_id: UUID


class PresupuestoDetalle(PresupuestoLeido):
    # Los meses anteriores a `mes` desde el primer límite, del más reciente al más antiguo.
    historial: list[MesDePresupuesto]


def _presupuesto_del_usuario(
    sesion: Session, usuario: Usuario, presupuesto_id: UUID
) -> Presupuesto:
    return propio(sesion, Presupuesto, usuario, presupuesto_id, "El presupuesto no existe")


def _limites(sesion: Session, presupuesto: Presupuesto) -> list[LimiteDePresupuesto]:
    """Los límites del `Presupuesto`, del mes más antiguo al más reciente."""
    return list(
        sesion.scalars(
            sa.select(LimiteDePresupuesto)
            .where(LimiteDePresupuesto.presupuesto_id == presupuesto.id)
            .order_by(LimiteDePresupuesto.mes)
        )
    )


def _gastos_por_mes(sesion: Session, presupuesto: Presupuesto) -> dict[date, Decimal]:
    """Lo gastado cada mes en la `Categoría`, en cualquier `Cuenta`."""
    mes = sa.cast(sa.func.date_trunc("month", Movimiento.fecha), sa.Date)
    filas = sesion.execute(
        sa.select(mes, sa.func.sum(Movimiento.monto))
        .where(
            Movimiento.usuario_id == presupuesto.usuario_id,
            Movimiento.categoria_id == presupuesto.categoria_id,
            Movimiento.tipo == TipoDeCategoria.GASTO,
        )
        .group_by(mes)
    )
    return {fila[0]: fila[1] for fila in filas}


def _comparar(mes: date, limite: Decimal, gastado: Decimal) -> MesDePresupuesto:
    if gastado >= limite:
        estado = Estado.EXCEDIDO
    elif gastado * 100 >= limite * 80:
        estado = Estado.CERCA
    else:
        estado = Estado.BIEN
    return MesDePresupuesto(
        mes=mes,
        limite=limite,
        gastado=gastado,
        porcentaje=int(gastado * 100 // limite),
        estado=estado,
    )


def _meses(sesion: Session, presupuesto: Presupuesto, hasta: date) -> list[MesDePresupuesto]:
    """Cada mes desde el primer límite hasta `hasta`, del más antiguo al más reciente."""
    limites = _limites(sesion, presupuesto)
    gastos = _gastos_por_mes(sesion, presupuesto)
    meses = []
    mes = limites[0].mes
    while mes <= hasta:
        limite = next(x.limite for x in reversed(limites) if x.mes <= mes)
        meses.append(_comparar(mes, limite, gastos.get(mes, Decimal("0.00"))))
        mes = (mes + timedelta(days=31)).replace(day=1)
    return meses


def _leido(presupuesto: Presupuesto, mes: MesDePresupuesto) -> PresupuestoLeido:
    return PresupuestoLeido(
        id=presupuesto.id, categoria_id=presupuesto.categoria_id, **mes.model_dump()
    )


def _del_mes(sesion: Session, presupuesto: Presupuesto, mes: date) -> list[MesDePresupuesto]:
    """Como `_meses`, o 404 si en `mes` el `Presupuesto` todavía no tenía límite."""
    meses = _meses(sesion, presupuesto, mes)
    if not meses:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "El presupuesto no regía en ese mes")
    return meses


def _fijar_limite(sesion: Session, presupuesto: Presupuesto, mes: date, limite: Decimal) -> None:
    """Fija el límite desde `mes`; si ese mes ya tenía uno propio, lo reemplaza."""
    sesion.execute(
        insert(LimiteDePresupuesto)
        .values(
            presupuesto_id=presupuesto.id, usuario_id=presupuesto.usuario_id, mes=mes, limite=limite
        )
        .on_conflict_do_update(index_elements=["presupuesto_id", "mes"], set_={"limite": limite})
    )


@router.post("", status_code=status.HTTP_201_CREATED)
def crear_presupuesto(
    datos: PresupuestoNuevo, usuario: UsuarioActual, sesion: Sesion
) -> PresupuestoLeido:
    """Fija un `Presupuesto` sobre una `Categoría` de gasto, desde `mes` en adelante."""
    categoria = sesion.get(Categoria, datos.categoria_id)
    if categoria is None or categoria.usuario_id != usuario.id:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "La categoría del presupuesto no existe"
        )
    if categoria.tipo != TipoDeCategoria.GASTO:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "Solo las categorías de gasto pueden tener presupuesto",
        )
    nombre = categoria.nombre
    presupuesto = Presupuesto(usuario_id=usuario.id, categoria_id=categoria.id)
    sesion.add(presupuesto)
    try:
        sesion.flush()
    except IntegrityError as error:
        sesion.rollback()
        diagnostico = getattr(error.orig, "diag", None)
        if getattr(diagnostico, "constraint_name", None) != PRESUPUESTO_UNICO:
            raise
        raise HTTPException(
            status.HTTP_409_CONFLICT, f"Ya tienes un presupuesto para «{nombre}»"
        ) from error
    _fijar_limite(sesion, presupuesto, datos.mes, datos.limite)
    sesion.commit()
    return _leido(presupuesto, _del_mes(sesion, presupuesto, datos.mes)[-1])


@router.get("")
def listar_presupuestos(mes: Mes, usuario: UsuarioActual, sesion: Sesion) -> list[PresupuestoLeido]:
    """Los `Presupuesto`s que rigen en `mes`, del más cercano (o pasado) de su límite al menos."""
    presupuestos = sesion.scalars(
        sa.select(Presupuesto)
        .where(Presupuesto.usuario_id == usuario.id)
        .order_by(Presupuesto.fecha_creacion, Presupuesto.id)
    )
    # shortcut: dos consultas por Presupuesto; agrupar en una si llegan a ser decenas.
    leidos = [_leido(p, meses[-1]) for p in presupuestos if (meses := _meses(sesion, p, mes))]
    return sorted(leidos, key=lambda p: p.gastado / p.limite, reverse=True)


@router.get("/alertas")
def listar_alertas(mes: Mes, usuario: UsuarioActual, sesion: Sesion) -> list[PresupuestoLeido]:
    """Los `Presupuesto`s de `mes` en `cerca` o `excedido`, del más pasado de su límite al menos."""
    return [p for p in listar_presupuestos(mes, usuario, sesion) if p.estado != Estado.BIEN]


@router.get("/{presupuesto_id}")
def leer_presupuesto(
    presupuesto_id: UUID, mes: Mes, usuario: UsuarioActual, sesion: Sesion
) -> PresupuestoDetalle:
    """Un `Presupuesto` en `mes`, con el historial de los meses anteriores."""
    presupuesto = _presupuesto_del_usuario(sesion, usuario, presupuesto_id)
    *anteriores, actual = _del_mes(sesion, presupuesto, mes)
    return PresupuestoDetalle(
        **_leido(presupuesto, actual).model_dump(), historial=anteriores[::-1]
    )


@router.patch("/{presupuesto_id}")
def editar_presupuesto(
    presupuesto_id: UUID, datos: PresupuestoEditado, usuario: UsuarioActual, sesion: Sesion
) -> PresupuestoLeido:
    """Cambia el límite desde `mes` en adelante; los meses anteriores conservan el suyo."""
    presupuesto = _presupuesto_del_usuario(sesion, usuario, presupuesto_id)
    _fijar_limite(sesion, presupuesto, datos.mes, datos.limite)
    sesion.commit()
    return _leido(presupuesto, _del_mes(sesion, presupuesto, datos.mes)[-1])


@router.delete("/{presupuesto_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_presupuesto(presupuesto_id: UUID, usuario: UsuarioActual, sesion: Sesion) -> None:
    """Elimina un `Presupuesto` y sus límites. Los `Movimiento`s no se tocan."""
    sesion.delete(_presupuesto_del_usuario(sesion, usuario, presupuesto_id))
    sesion.commit()
