from datetime import date
from decimal import Decimal
from uuid import UUID

import sqlalchemy as sa
from fastapi import APIRouter, HTTPException, status
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from cuentas_claras_api.auth import Usuario, UsuarioActual
from cuentas_claras_api.categorias.tablas import (
    Categoria,
    TipoDeCategoria,
)
from cuentas_claras_api.comun.propios import propio
from cuentas_claras_api.db import Sesion
from cuentas_claras_api.errores import conflicto_si_repite
from cuentas_claras_api.movimientos.tablas import Movimiento
from cuentas_claras_api.presupuestos import calculo
from cuentas_claras_api.presupuestos.peticiones import Mes, PresupuestoEditado, PresupuestoNuevo
from cuentas_claras_api.presupuestos.respuestas import (
    Estado,
    MesDePresupuesto,
    PresupuestoDetalle,
    PresupuestoLeido,
)
from cuentas_claras_api.presupuestos.tablas import (
    PRESUPUESTO_UNICO,
    LimiteDePresupuesto,
    Presupuesto,
)

router = APIRouter(prefix="/presupuestos", tags=["presupuestos"])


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


def _meses(sesion: Session, presupuesto: Presupuesto, hasta: date) -> list[MesDePresupuesto]:
    """Cada mes desde el primer límite hasta `hasta`, del más antiguo al más reciente."""
    limites = [(x.mes, x.limite) for x in _limites(sesion, presupuesto)]
    return calculo.meses(limites, _gastos_por_mes(sesion, presupuesto), hasta)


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
    repetido = f"Ya tienes un presupuesto para «{categoria.nombre}»"
    presupuesto = Presupuesto(usuario_id=usuario.id, categoria_id=categoria.id)
    sesion.add(presupuesto)
    with conflicto_si_repite(sesion, PRESUPUESTO_UNICO, repetido):
        sesion.flush()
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
