from uuid import UUID

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from cuentas_claras_api.auth import Usuario, UsuarioActual
from cuentas_claras_api.comun.propios import propio
from cuentas_claras_api.cuentas.consultas import calcular_saldos, renglones_de
from cuentas_claras_api.cuentas.peticiones import CuentaEditada, CuentaNueva
from cuentas_claras_api.cuentas.respuestas import CuentaConSaldo, Renglon
from cuentas_claras_api.cuentas.tablas import Cuenta
from cuentas_claras_api.db import Sesion

router = APIRouter(prefix="/cuentas", tags=["cuentas"])


def _con_saldo(sesion: Sesion, cuentas: list[Cuenta]) -> list[CuentaConSaldo]:
    saldos = calcular_saldos(sesion, cuentas)
    return [
        CuentaConSaldo(
            id=cuenta.id,
            nombre=cuenta.nombre,
            tipo=cuenta.tipo,
            saldo_inicial=cuenta.saldo_inicial,
            fecha_saldo_inicial=cuenta.fecha_saldo_inicial,
            color=cuenta.color,
            saldo=saldos[cuenta.id],
        )
        for cuenta in cuentas
    ]


def _cuenta_propia(sesion: Sesion, usuario: Usuario, cuenta_id: UUID) -> Cuenta:
    """La `Cuenta` pedida si es del usuario. La de otro usuario es como si no existiera: 404."""
    return propio(sesion, Cuenta, usuario, cuenta_id, "Cuenta no encontrada")


@router.post("", status_code=status.HTTP_201_CREATED)
def crear_cuenta(datos: CuentaNueva, usuario: UsuarioActual, sesion: Sesion) -> CuentaConSaldo:
    """Crea una `Cuenta` con su `Saldo inicial` y su fecha de corte."""
    cuenta = Cuenta(usuario_id=usuario.id, **datos.model_dump())
    sesion.add(cuenta)
    sesion.commit()
    return _con_saldo(sesion, [cuenta])[0]


@router.get("")
def listar_cuentas(usuario: UsuarioActual, sesion: Sesion) -> list[CuentaConSaldo]:
    """Las `Cuenta`s del usuario con su saldo, de la más antigua a la más reciente."""
    cuentas = sesion.scalars(
        select(Cuenta)
        .where(Cuenta.usuario_id == usuario.id)
        .order_by(Cuenta.fecha_creacion, Cuenta.id)
    ).all()
    return _con_saldo(sesion, list(cuentas))


@router.get("/{cuenta_id}")
def leer_cuenta(cuenta_id: UUID, usuario: UsuarioActual, sesion: Sesion) -> CuentaConSaldo:
    """Una `Cuenta` del usuario con su saldo."""
    return _con_saldo(sesion, [_cuenta_propia(sesion, usuario, cuenta_id)])[0]


@router.patch("/{cuenta_id}")
def editar_cuenta(
    cuenta_id: UUID, datos: CuentaEditada, usuario: UsuarioActual, sesion: Sesion
) -> CuentaConSaldo:
    """Cambia el nombre, el color, el `Saldo inicial` o la fecha de corte.

    Lo que no se envía no cambia.
    """
    cuenta = _cuenta_propia(sesion, usuario, cuenta_id)
    for campo, valor in datos.model_dump(exclude_none=True).items():
        setattr(cuenta, campo, valor)
    sesion.commit()
    return _con_saldo(sesion, [cuenta])[0]


@router.delete("/{cuenta_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_cuenta(cuenta_id: UUID, usuario: UsuarioActual, sesion: Sesion) -> None:
    """Elimina una `Cuenta` del usuario, salvo que tenga `Movimiento`s o `Transferencia`s: 409."""
    sesion.delete(_cuenta_propia(sesion, usuario, cuenta_id))
    try:
        sesion.commit()
    except IntegrityError as error:
        # Lo impide la base de datos: las claves foráneas hacia `cuenta` son RESTRICT.
        sesion.rollback()
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "No se puede eliminar una cuenta que tiene movimientos o transferencias",
        ) from error


@router.get("/{cuenta_id}/renglones")
def listar_renglones(cuenta_id: UUID, usuario: UsuarioActual, sesion: Sesion) -> list[Renglon]:
    """Los `Renglón`es de una `Cuenta`, del más nuevo al más viejo.

    El `Saldo inicial` más los renglones que afectan el saldo da el saldo de la `Cuenta`.
    """
    return renglones_de(sesion, _cuenta_propia(sesion, usuario, cuenta_id))
