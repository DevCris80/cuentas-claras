from datetime import date
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError

from cuentas_claras_api.auth import Usuario, UsuarioActual
from cuentas_claras_api.db import Sesion
from cuentas_claras_api.modelos import (
    Cuenta,
    Movimiento,
    TipoDeCategoria,
    TipoDeCuenta,
    Transferencia,
)
from cuentas_claras_api.saldos import calcular_saldos

router = APIRouter(prefix="/cuentas", tags=["cuentas"])

Nombre = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
# Montos en COP, con el mismo tamaño que la columna `Numeric(14, 2)`.
Dinero = Annotated[Decimal, Field(max_digits=14, decimal_places=2)]


class CuentaNueva(BaseModel):
    nombre: Nombre
    tipo: TipoDeCuenta
    saldo_inicial: Dinero = Decimal(0)
    fecha_saldo_inicial: date = Field(default_factory=date.today)


class CuentaEditada(BaseModel):
    # El `tipo` no se edita: mandarlo (o cualquier otro campo) es un error, no se ignora.
    model_config = ConfigDict(extra="forbid")

    nombre: Nombre | None = None
    saldo_inicial: Dinero | None = None
    fecha_saldo_inicial: date | None = None


class CuentaConSaldo(BaseModel):
    id: UUID
    nombre: str
    tipo: TipoDeCuenta
    saldo_inicial: Decimal
    fecha_saldo_inicial: date
    saldo: Decimal


class Renglon(BaseModel):
    """Una línea del detalle de una `Cuenta`: un `Movimiento` o una `Transferencia`."""

    clase: Literal["movimiento", "transferencia"]
    id: UUID
    fecha: date
    descripcion: str
    # Con signo, visto desde esta `Cuenta`: positivo si entra plata, negativo si sale.
    monto: Decimal
    # Falso si es anterior a la fecha de corte: ya está reflejado en el `Saldo inicial`.
    afecta_saldo: bool
    # Solo en un `Movimiento`.
    categoria_id: UUID | None
    # Solo en una `Transferencia`: la `Cuenta` del otro lado.
    otra_cuenta_id: UUID | None


def _con_saldo(sesion: Sesion, cuentas: list[Cuenta]) -> list[CuentaConSaldo]:
    saldos = calcular_saldos(sesion, cuentas)
    return [
        CuentaConSaldo(
            id=cuenta.id,
            nombre=cuenta.nombre,
            tipo=cuenta.tipo,
            saldo_inicial=cuenta.saldo_inicial,
            fecha_saldo_inicial=cuenta.fecha_saldo_inicial,
            saldo=saldos[cuenta.id],
        )
        for cuenta in cuentas
    ]


def _cuenta_propia(sesion: Sesion, usuario: Usuario, cuenta_id: UUID) -> Cuenta:
    """La `Cuenta` pedida si es del usuario. La de otro usuario es como si no existiera: 404."""
    cuenta = sesion.scalar(
        select(Cuenta).where(Cuenta.id == cuenta_id, Cuenta.usuario_id == usuario.id)
    )
    if cuenta is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Cuenta no encontrada")
    return cuenta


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
    """Cambia el nombre, el `Saldo inicial` o la fecha de corte; lo que no se envía no cambia."""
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
    """Los `Movimiento`s y `Transferencia`s de una `Cuenta`, mezclados, del más nuevo al más viejo.

    El `Saldo inicial` más los renglones que afectan el saldo da el saldo de la `Cuenta`.
    """
    cuenta = _cuenta_propia(sesion, usuario, cuenta_id)
    movimientos = sesion.scalars(select(Movimiento).where(Movimiento.cuenta_id == cuenta.id))
    transferencias = sesion.scalars(
        select(Transferencia).where(
            or_(
                Transferencia.cuenta_origen_id == cuenta.id,
                Transferencia.cuenta_destino_id == cuenta.id,
            )
        )
    )
    renglones = [
        (
            m.fecha_creacion,
            Renglon(
                clase="movimiento",
                id=m.id,
                fecha=m.fecha,
                descripcion=m.descripcion,
                monto=m.monto if m.tipo == TipoDeCategoria.INGRESO else -m.monto,
                afecta_saldo=m.fecha >= cuenta.fecha_saldo_inicial,
                categoria_id=m.categoria_id,
                otra_cuenta_id=None,
            ),
        )
        for m in movimientos
    ] + [
        (
            t.fecha_creacion,
            Renglon(
                clase="transferencia",
                id=t.id,
                fecha=t.fecha,
                descripcion=t.descripcion,
                monto=t.monto if t.cuenta_destino_id == cuenta.id else -t.monto,
                afecta_saldo=t.fecha >= cuenta.fecha_saldo_inicial,
                categoria_id=None,
                otra_cuenta_id=(
                    t.cuenta_origen_id if t.cuenta_destino_id == cuenta.id else t.cuenta_destino_id
                ),
            ),
        )
        for t in transferencias
    ]
    renglones.sort(key=lambda par: (par[1].fecha, par[0], par[1].id), reverse=True)
    return [renglon for _, renglon in renglones]
