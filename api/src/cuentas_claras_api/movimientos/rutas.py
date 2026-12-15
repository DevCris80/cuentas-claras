from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from cuentas_claras_api.auth import Usuario, UsuarioActual
from cuentas_claras_api.bolsillos.consultas import ciclo_actual
from cuentas_claras_api.bolsillos.tablas import Bolsillo, Recarga
from cuentas_claras_api.categorias.tablas import (
    Categoria,
    TipoDeCategoria,
)
from cuentas_claras_api.comun.propios import propio
from cuentas_claras_api.cuentas.tablas import Cuenta, TipoDeCuenta
from cuentas_claras_api.db import Sesion
from cuentas_claras_api.deudas.consultas import atender_corte, verificar_pago_a_deuda
from cuentas_claras_api.deudas.tablas import Deuda
from cuentas_claras_api.movimientos.peticiones import MovimientoEditado, MovimientoNuevo
from cuentas_claras_api.movimientos.respuestas import MovimientoLeido
from cuentas_claras_api.movimientos.tablas import Movimiento

router = APIRouter(prefix="/movimientos", tags=["movimientos"])


@dataclass(frozen=True)
class _MovimientoAnterior:
    cuenta_id: UUID
    tipo: TipoDeCategoria
    monto: Decimal
    fecha: date


def _movimiento_del_usuario(
    sesion: Session, usuario: Usuario, movimiento_id: UUID, *, bloquear: bool = False
) -> Movimiento:
    """El `Movimiento` pedido, o 404 si no existe o es de otro usuario."""
    return propio(
        sesion,
        Movimiento,
        usuario,
        movimiento_id,
        "El movimiento no existe",
        bloquear=bloquear,
    )


def _aporte_a_cuenta(anterior: _MovimientoAnterior, cuenta: Cuenta) -> Decimal:
    """Efecto con signo que el `Movimiento` tenía antes de editarse sobre el saldo de `cuenta`."""
    if anterior.cuenta_id != cuenta.id or anterior.fecha < cuenta.fecha_saldo_inicial:
        return Decimal("0.00")
    return anterior.monto if anterior.tipo == TipoDeCategoria.INGRESO else -anterior.monto


def _validar(
    sesion: Session,
    usuario: Usuario,
    movimiento: Movimiento,
    *,
    anterior: _MovimientoAnterior | None = None,
) -> None:
    """422 si la `Cuenta` o la `Categoría` no son del usuario, o si el tipo no es el de esta.

    También si el `Bolsillo` vinculado no es del usuario o de esa `Categoría`, si es un ingreso
    con bolsillo, o si es un ingreso sobre una `Deuda` que supera lo que se debe.

    Se llama al registrar y al editar, con los cambios ya aplicados al `Movimiento`. La
    `Cuenta` o `Categoría` de otro usuario es como si no existiera.
    """
    # Sin autoflush: al editar, estas lecturas no deben mandar a la base de datos un cambio
    # que todavía no se sabe si es válido.
    with sesion.no_autoflush:
        cuenta = sesion.get(Cuenta, movimiento.cuenta_id)
        categoria = sesion.get(Categoria, movimiento.categoria_id)
        bolsillo = sesion.get(Bolsillo, movimiento.bolsillo_id) if movimiento.bolsillo_id else None
        if cuenta is None or cuenta.usuario_id != usuario.id:
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_CONTENT, "La cuenta del movimiento no existe"
            )
        if categoria is None or categoria.usuario_id != usuario.id:
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_CONTENT, "La categoría del movimiento no existe"
            )
        if categoria.tipo != movimiento.tipo:
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_CONTENT,
                f"La categoría «{categoria.nombre}» es de {categoria.tipo}: "
                f"no sirve para un movimiento de {movimiento.tipo}",
            )
        if movimiento.bolsillo_id is not None:
            if bolsillo is None or bolsillo.usuario_id != usuario.id:
                raise HTTPException(
                    status.HTTP_422_UNPROCESSABLE_CONTENT, "El bolsillo del movimiento no existe"
                )
            if movimiento.tipo != TipoDeCategoria.GASTO:
                raise HTTPException(
                    status.HTTP_422_UNPROCESSABLE_CONTENT,
                    "Solo un gasto se descuenta de un bolsillo",
                )
            if bolsillo.categoria_id != categoria.id:
                raise HTTPException(
                    status.HTTP_422_UNPROCESSABLE_CONTENT,
                    f"El bolsillo «{bolsillo.nombre}» no es de la categoría «{categoria.nombre}»",
                )
        if cuenta.tipo == TipoDeCuenta.DEUDA and movimiento.tipo == TipoDeCategoria.INGRESO:
            cuenta_bloqueada = propio(
                sesion,
                Cuenta,
                usuario,
                cuenta.id,
                "La cuenta del movimiento no existe",
                bloquear=True,
            )
            verificar_pago_a_deuda(
                sesion,
                cuenta_bloqueada,
                monto_nuevo=movimiento.monto,
                fecha_nueva=movimiento.fecha,
                aporte_anterior=_aporte_a_cuenta(anterior, cuenta_bloqueada)
                if anterior is not None
                else Decimal("0.00"),
            )


def _recargar(sesion: Session, usuario: Usuario, ingreso: Movimiento, bolsillo_id: UUID) -> None:
    """Recarga el `Ciclo` actual del `Bolsillo` con el monto y la fecha del ingreso."""
    if ingreso.tipo != TipoDeCategoria.INGRESO:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "Solo un ingreso recarga un bolsillo"
        )
    # Bloqueado: la recarga no puede colarse en un `Ciclo` que otra petición está cerrando.
    bolsillo = sesion.get(Bolsillo, bolsillo_id, with_for_update=True)
    if bolsillo is None or bolsillo.usuario_id != usuario.id:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "El bolsillo a recargar no existe"
        )
    ciclo_id = ciclo_actual(sesion, bolsillo.id).id
    # El `Movimiento` tiene que existir antes que la recarga que apunta a él.
    sesion.flush()
    sesion.add(
        Recarga(
            usuario_id=usuario.id,
            ciclo_id=ciclo_id,
            movimiento_id=ingreso.id,
            monto=ingreso.monto,
            fecha=ingreso.fecha,
        )
    )


@router.post("", status_code=status.HTTP_201_CREATED, response_model=MovimientoLeido)
def registrar_movimiento(
    datos: MovimientoNuevo, usuario: UsuarioActual, sesion: Sesion
) -> Movimiento:
    """Registra un `Movimiento` de ingreso o de gasto en una `Cuenta` del usuario.

    Si es un ingreso sobre una `Deuda`, 422 si supera lo que se debe (desde su fecha de corte).
    """
    movimiento = Movimiento(
        usuario_id=usuario.id,
        **datos.model_dump(exclude={"recarga_bolsillo_id", "cuota_de_manejo_del_corte"}),
    )
    _validar(sesion, usuario, movimiento)
    if datos.cuota_de_manejo_del_corte is not None:
        # En la misma transacción del gasto: no queda uno sin el otro.
        deuda = sesion.get(Deuda, movimiento.cuenta_id)
        if deuda is None or movimiento.tipo != TipoDeCategoria.GASTO:
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_CONTENT,
                "La cuota de manejo es un gasto de la tarjeta",
            )
        atender_corte(deuda, datos.cuota_de_manejo_del_corte)
    sesion.add(movimiento)
    if datos.recarga_bolsillo_id is not None:
        _recargar(sesion, usuario, movimiento, datos.recarga_bolsillo_id)
    sesion.commit()
    return movimiento


@router.get("", response_model=list[MovimientoLeido])
def listar_movimientos(
    usuario: UsuarioActual,
    sesion: Sesion,
    fecha_desde: date | None = None,
    fecha_hasta: date | None = None,
    tipo: TipoDeCategoria | None = None,
    categoria_id: Annotated[list[UUID] | None, Query()] = None,
    cuenta_id: UUID | None = None,
    limite: Annotated[int | None, Query(ge=1, le=500)] = None,
) -> Sequence[Movimiento]:
    """Los `Movimiento`s del usuario, del más reciente al más antiguo.

    Entre los de una misma fecha va primero el último que se registró. Los filtros se
    combinan: sin ninguno van todos; las dos fechas del rango entran en él, y repetir
    `categoria_id` trae los de cualquiera de esas `Categoría`s. Con `limite` solo
    vienen los primeros de esa lista (los más recientes). Filtrar por una
    `Cuenta` o `Categoría` que no existe, o de otro usuario, da una lista vacía.
    """
    if fecha_desde is not None and fecha_hasta is not None and fecha_desde > fecha_hasta:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "La fecha «desde» no puede ser posterior a la fecha «hasta»",
        )
    # Siempre acotada al usuario: ningún filtro puede traer Movimientos ajenos.
    consulta = select(Movimiento).where(Movimiento.usuario_id == usuario.id)
    if fecha_desde is not None:
        consulta = consulta.where(Movimiento.fecha >= fecha_desde)
    if fecha_hasta is not None:
        consulta = consulta.where(Movimiento.fecha <= fecha_hasta)
    if tipo is not None:
        consulta = consulta.where(Movimiento.tipo == tipo)
    if categoria_id:
        consulta = consulta.where(Movimiento.categoria_id.in_(categoria_id))
    if cuenta_id is not None:
        consulta = consulta.where(Movimiento.cuenta_id == cuenta_id)
    return sesion.scalars(
        consulta.order_by(
            Movimiento.fecha.desc(), Movimiento.fecha_creacion.desc(), Movimiento.id
        ).limit(limite)
    ).all()


@router.get("/{movimiento_id}", response_model=MovimientoLeido)
def leer_movimiento(movimiento_id: UUID, usuario: UsuarioActual, sesion: Sesion) -> Movimiento:
    """Un `Movimiento` del usuario."""
    return _movimiento_del_usuario(sesion, usuario, movimiento_id)


@router.patch("/{movimiento_id}", response_model=MovimientoLeido)
def editar_movimiento(
    movimiento_id: UUID, datos: MovimientoEditado, usuario: UsuarioActual, sesion: Sesion
) -> Movimiento:
    """Cambia los campos enviados de un `Movimiento`; lo que no se envía no cambia.

    Si queda como ingreso sobre una `Deuda`, 422 si supera lo que se debe o aumenta un sobrepago.
    """
    movimiento = _movimiento_del_usuario(sesion, usuario, movimiento_id, bloquear=True)
    anterior = _MovimientoAnterior(
        cuenta_id=movimiento.cuenta_id,
        tipo=movimiento.tipo,
        monto=movimiento.monto,
        fecha=movimiento.fecha,
    )
    for campo, valor in datos.model_dump(exclude_unset=True).items():
        if valor is not None or campo == "bolsillo_id":
            setattr(movimiento, campo, valor)
    _validar(sesion, usuario, movimiento, anterior=anterior)
    recarga = sesion.scalar(select(Recarga).where(Recarga.movimiento_id == movimiento.id))
    if recarga is not None:
        if movimiento.tipo != TipoDeCategoria.INGRESO:
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_CONTENT,
                "Este ingreso recargó un bolsillo: para volverlo gasto, elimínalo y regístralo",
            )
        recarga.monto, recarga.fecha = movimiento.monto, movimiento.fecha
    sesion.commit()
    return movimiento


@router.delete("/{movimiento_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_movimiento(movimiento_id: UUID, usuario: UsuarioActual, sesion: Sesion) -> None:
    """Elimina un `Movimiento` del usuario."""
    sesion.delete(_movimiento_del_usuario(sesion, usuario, movimiento_id))
    sesion.commit()
