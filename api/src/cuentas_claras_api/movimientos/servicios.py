"""Servicios compartidos para consultar, crear y editar `Movimiento`s."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from cuentas_claras_api.auth import Usuario
from cuentas_claras_api.bolsillos.consultas import ciclo_actual
from cuentas_claras_api.bolsillos.tablas import Bolsillo, Recarga
from cuentas_claras_api.categorias.tablas import Categoria, TipoDeCategoria
from cuentas_claras_api.comun.propios import propio
from cuentas_claras_api.cuentas.tablas import Cuenta, TipoDeCuenta
from cuentas_claras_api.deudas.consultas import atender_corte, verificar_pago_a_deuda
from cuentas_claras_api.deudas.tablas import Deuda
from cuentas_claras_api.movimientos.peticiones import MovimientoEditado, MovimientoNuevo
from cuentas_claras_api.movimientos.tablas import Movimiento


@dataclass(frozen=True)
class _MovimientoAnterior:
    cuenta_id: UUID
    tipo: TipoDeCategoria
    monto: Decimal
    fecha: date


def movimiento_del_usuario(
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


def crear_movimiento(
    sesion: Session, usuario: Usuario, datos: MovimientoNuevo, *, commit: bool = True
) -> Movimiento:
    """Registra un `Movimiento` de ingreso o de gasto en una `Cuenta` del usuario.

    Si es un ingreso sobre una `Deuda`, 422 si supera lo que se debe (desde su fecha de corte).
    Con `commit=False` hace `flush` en vez de `commit`, para componer el alta dentro de una
    transacción mayor.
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
    if commit:
        sesion.commit()
    else:
        sesion.flush()
    return movimiento


def modificar_movimiento(
    sesion: Session,
    usuario: Usuario,
    movimiento_id: UUID,
    datos: MovimientoEditado,
    *,
    commit: bool = True,
) -> Movimiento:
    """Cambia los campos enviados de un `Movimiento`; lo que no se envía no cambia.

    Si queda como ingreso sobre una `Deuda`, 422 si supera lo que se debe o aumenta un sobrepago.
    Con `commit=False` hace `flush` en vez de `commit`, para componer la edición dentro de una
    transacción mayor.
    """
    movimiento = movimiento_del_usuario(sesion, usuario, movimiento_id, bloquear=True)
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
    if commit:
        sesion.commit()
    else:
        sesion.flush()
    return movimiento
