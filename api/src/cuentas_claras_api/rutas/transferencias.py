from collections.abc import Sequence
from datetime import date
from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from cuentas_claras_api.auth import Usuario, UsuarioActual
from cuentas_claras_api.db import Sesion
from cuentas_claras_api.esquemas import Descripcion, Monto
from cuentas_claras_api.modelos import Cuenta, Transferencia
from cuentas_claras_api.propios import propio

router = APIRouter(prefix="/transferencias", tags=["transferencias"])


class TransferenciaNueva(BaseModel):
    cuenta_origen_id: UUID
    cuenta_destino_id: UUID
    monto: Monto
    fecha: date
    descripcion: Descripcion = ""


class TransferenciaEditada(BaseModel):
    # Mandar un campo que no existe es un error, no algo que se ignora en silencio.
    model_config = ConfigDict(extra="forbid")

    cuenta_origen_id: UUID | None = None
    cuenta_destino_id: UUID | None = None
    monto: Monto | None = None
    fecha: date | None = None
    descripcion: Descripcion | None = None


class TransferenciaLeida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    cuenta_origen_id: UUID
    cuenta_destino_id: UUID
    monto: Decimal
    fecha: date
    descripcion: str


def _transferencia_propia(
    sesion: Session, usuario: Usuario, transferencia_id: UUID
) -> Transferencia:
    """La `Transferencia` pedida si es del usuario. La de otro es como si no existiera: 404."""
    return propio(sesion, Transferencia, usuario, transferencia_id, "Transferencia no encontrada")


def _validar_cuentas(sesion: Session, usuario: Usuario, origen_id: UUID, destino_id: UUID) -> None:
    """422 si origen y destino no son dos `Cuenta`s distintas del usuario.

    La `Cuenta` de otro usuario es como si no existiera.
    """
    if origen_id == destino_id:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "La cuenta origen y la cuenta destino deben ser distintas",
        )
    propias = set(
        sesion.scalars(
            select(Cuenta.id).where(
                Cuenta.usuario_id == usuario.id, Cuenta.id.in_([origen_id, destino_id])
            )
        )
    )
    for cuenta_id, lado in ((origen_id, "origen"), (destino_id, "destino")):
        if cuenta_id not in propias:
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_CONTENT, f"La cuenta {lado} no existe"
            )


@router.post("", status_code=status.HTTP_201_CREATED, response_model=TransferenciaLeida)
def crear_transferencia(
    datos: TransferenciaNueva, usuario: UsuarioActual, sesion: Sesion
) -> Transferencia:
    """Registra una `Transferencia` entre dos `Cuenta`s del usuario."""
    _validar_cuentas(sesion, usuario, datos.cuenta_origen_id, datos.cuenta_destino_id)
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
    """Cambia cualquier campo de una `Transferencia`; lo que no se envía no cambia."""
    transferencia = _transferencia_propia(sesion, usuario, transferencia_id)
    cambios = datos.model_dump(exclude_none=True)
    # Se valida cómo quedaría la `Transferencia` con el cambio ya aplicado.
    _validar_cuentas(
        sesion,
        usuario,
        cambios.get("cuenta_origen_id", transferencia.cuenta_origen_id),
        cambios.get("cuenta_destino_id", transferencia.cuenta_destino_id),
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
