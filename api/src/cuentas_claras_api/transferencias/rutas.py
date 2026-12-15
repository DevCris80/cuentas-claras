from collections.abc import Sequence
from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from cuentas_claras_api.auth import Usuario, UsuarioActual
from cuentas_claras_api.comun.propios import propio
from cuentas_claras_api.cuentas.tablas import Cuenta, TipoDeCuenta
from cuentas_claras_api.db import Sesion
from cuentas_claras_api.deudas.consultas import verificar_pago_a_deuda
from cuentas_claras_api.transferencias.peticiones import TransferenciaEditada, TransferenciaNueva
from cuentas_claras_api.transferencias.respuestas import TransferenciaLeida
from cuentas_claras_api.transferencias.tablas import Transferencia

router = APIRouter(prefix="/transferencias", tags=["transferencias"])


def _transferencia_propia(
    sesion: Session, usuario: Usuario, transferencia_id: UUID, *, bloquear: bool = False
) -> Transferencia:
    """La `Transferencia` pedida si es del usuario. La de otro es como si no existiera: 404."""
    return propio(
        sesion,
        Transferencia,
        usuario,
        transferencia_id,
        "Transferencia no encontrada",
        bloquear=bloquear,
    )


def _validar_cuentas(
    sesion: Session, usuario: Usuario, origen_id: UUID, destino_id: UUID
) -> dict[UUID, Cuenta]:
    """Las `Cuenta`s origen y destino bloqueadas en orden si son del usuario; si no, 422.

    La `Cuenta` de otro usuario es como si no existiera.
    """
    if origen_id == destino_id:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "La cuenta origen y la cuenta destino deben ser distintas",
        )
    # Orden fijo por id para que transferencias cruzadas concurrentes no se interbloqueen.
    cuentas = {
        cuenta.id: cuenta
        for cuenta in sesion.scalars(
            select(Cuenta)
            .where(Cuenta.usuario_id == usuario.id, Cuenta.id.in_([origen_id, destino_id]))
            .order_by(Cuenta.id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
    }
    for cuenta_id, lado in ((origen_id, "origen"), (destino_id, "destino")):
        if cuenta_id not in cuentas:
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_CONTENT, f"La cuenta {lado} no existe"
            )
    return cuentas


def _aporte_a_cuenta(transferencia: Transferencia, cuenta: Cuenta) -> Decimal:
    """Efecto con signo que la `Transferencia` actual tenía sobre el saldo de `cuenta`."""
    if transferencia.fecha < cuenta.fecha_saldo_inicial:
        return Decimal("0.00")
    if transferencia.cuenta_destino_id == cuenta.id:
        return transferencia.monto
    if transferencia.cuenta_origen_id == cuenta.id:
        return -transferencia.monto
    return Decimal("0.00")


@router.post("", status_code=status.HTTP_201_CREATED, response_model=TransferenciaLeida)
def crear_transferencia(
    datos: TransferenciaNueva, usuario: UsuarioActual, sesion: Sesion
) -> Transferencia:
    """Registra una `Transferencia` entre dos `Cuenta`s del usuario.

    Si el destino es una `Deuda`, 422 si el pago supera lo que se debe (desde su fecha de corte).
    """
    cuentas = _validar_cuentas(sesion, usuario, datos.cuenta_origen_id, datos.cuenta_destino_id)
    destino = cuentas[datos.cuenta_destino_id]
    if destino.tipo == TipoDeCuenta.DEUDA:
        verificar_pago_a_deuda(sesion, destino, monto_nuevo=datos.monto, fecha_nueva=datos.fecha)
    transferencia = Transferencia(usuario_id=usuario.id, **datos.model_dump())
    sesion.add(transferencia)
    sesion.commit()
    return transferencia


@router.get("", response_model=list[TransferenciaLeida])
def listar_transferencias(usuario: UsuarioActual, sesion: Sesion) -> Sequence[Transferencia]:
    """Las `Transferencia`s del usuario, de la fecha más reciente a la más antigua."""
    return sesion.scalars(
        select(Transferencia)
        .where(Transferencia.usuario_id == usuario.id)
        # Las de una misma fecha, primero la última que se registró.
        .order_by(
            Transferencia.fecha.desc(),
            Transferencia.fecha_creacion.desc(),
            Transferencia.id.desc(),
        )
    ).all()


@router.get("/{transferencia_id}", response_model=TransferenciaLeida)
def leer_transferencia(
    transferencia_id: UUID, usuario: UsuarioActual, sesion: Sesion
) -> Transferencia:
    """Una `Transferencia` del usuario."""
    return _transferencia_propia(sesion, usuario, transferencia_id)


@router.patch("/{transferencia_id}", response_model=TransferenciaLeida)
def editar_transferencia(
    transferencia_id: UUID, datos: TransferenciaEditada, usuario: UsuarioActual, sesion: Sesion
) -> Transferencia:
    """Cambia cualquier campo de una `Transferencia`; lo que no se envía no cambia.

    Si queda entrando a una `Deuda`, 422 si supera lo que se debe o aumenta un sobrepago.
    """
    transferencia = _transferencia_propia(sesion, usuario, transferencia_id, bloquear=True)
    cambios = datos.model_dump(exclude_none=True)
    origen_id = datos.cuenta_origen_id or transferencia.cuenta_origen_id
    destino_id = datos.cuenta_destino_id or transferencia.cuenta_destino_id
    # Se valida cómo quedaría la `Transferencia` con el cambio ya aplicado.
    cuentas = _validar_cuentas(sesion, usuario, origen_id, destino_id)
    destino = cuentas[destino_id]
    if destino.tipo == TipoDeCuenta.DEUDA:
        verificar_pago_a_deuda(
            sesion,
            destino,
            monto_nuevo=datos.monto if datos.monto is not None else transferencia.monto,
            fecha_nueva=datos.fecha if datos.fecha is not None else transferencia.fecha,
            aporte_anterior=_aporte_a_cuenta(transferencia, destino),
        )
    for campo, valor in cambios.items():
        setattr(transferencia, campo, valor)
    sesion.commit()
    return transferencia


@router.delete("/{transferencia_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_transferencia(transferencia_id: UUID, usuario: UsuarioActual, sesion: Sesion) -> None:
    """Elimina una `Transferencia` del usuario."""
    sesion.delete(_transferencia_propia(sesion, usuario, transferencia_id))
    sesion.commit()
