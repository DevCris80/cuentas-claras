from datetime import date, datetime
from decimal import Decimal
from typing import Annotated
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from cuentas_claras_api.auth import Usuario, UsuarioActual
from cuentas_claras_api.db import Sesion
from cuentas_claras_api.modelos import COLOR_POR_DEFECTO, Color, Cuenta, TipoDeCuenta
from cuentas_claras_api.saldos import Renglon, calcular_saldos, renglones_de

router = APIRouter(prefix="/cuentas", tags=["cuentas"])

Nombre = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
# Montos en COP, con el mismo tamaño que la columna `Numeric(14, 2)`.
Dinero = Annotated[Decimal, Field(max_digits=14, decimal_places=2)]


def _hoy() -> date:
    """La fecha de hoy en Colombia, no la del reloj del servidor (que suele estar en UTC).

    De noche en Colombia ya es mañana en UTC: una fecha de corte un día adelantada dejaría
    fuera del saldo los `Movimiento`s de hoy.
    """
    return datetime.now(ZoneInfo("America/Bogota")).date()


class CuentaNueva(BaseModel):
    nombre: Nombre
    tipo: TipoDeCuenta
    saldo_inicial: Dinero = Decimal(0)
    fecha_saldo_inicial: date = Field(default_factory=lambda: _hoy())
    color: Color = COLOR_POR_DEFECTO


class CuentaEditada(BaseModel):
    # El `tipo` no se edita: mandarlo (o cualquier otro campo) es un error, no se ignora.
    model_config = ConfigDict(extra="forbid")

    nombre: Nombre | None = None
    saldo_inicial: Dinero | None = None
    fecha_saldo_inicial: date | None = None
    color: Color | None = None


class CuentaConSaldo(BaseModel):
    id: UUID
    nombre: str
    tipo: TipoDeCuenta
    saldo_inicial: Decimal
    fecha_saldo_inicial: date
    color: Color
    saldo: Decimal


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
