"""Las `Cuenta`s de dinero y `Categoría`s de un usuario, que son lo único que el bot ofrece."""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from cuentas_claras_api.categorias.tablas import Categoria, TipoDeCategoria
from cuentas_claras_api.cuentas.tablas import Cuenta, TipoDeCuenta


def cuentas_del_usuario(sesion: Session, usuario_id: UUID) -> Sequence[Cuenta]:
    """Todas, también las `Deuda`s: hacen falta para reconocer y rechazar un gasto con ellas."""
    return sesion.scalars(
        select(Cuenta)
        .where(Cuenta.usuario_id == usuario_id)
        .order_by(func.lower(Cuenta.nombre), Cuenta.id)
    ).all()


def cuentas_de_dinero(sesion: Session, usuario_id: UUID) -> list[Cuenta]:
    return [c for c in cuentas_del_usuario(sesion, usuario_id) if c.tipo != TipoDeCuenta.DEUDA]


def categorias_del_usuario(
    sesion: Session, usuario_id: UUID, tipo: TipoDeCategoria | None = None
) -> Sequence[Categoria]:
    consulta = (
        select(Categoria)
        .where(Categoria.usuario_id == usuario_id)
        .order_by(func.lower(Categoria.nombre), Categoria.id)
    )
    if tipo is not None:
        consulta = consulta.where(Categoria.tipo == tipo)
    return sesion.scalars(consulta).all()
