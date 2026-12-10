"""Las `Categoría`s que todo usuario encuentra la primera vez."""

from uuid import UUID

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from cuentas_claras_api.categorias.tablas import (
    Categoria,
    CategoriasIniciales,
    Icono,
    TipoDeCategoria,
)
from cuentas_claras_api.comun.tablas import Color

_GASTO, _INGRESO = TipoDeCategoria.GASTO, TipoDeCategoria.INGRESO
PREDEFINIDAS = [
    ("Comida", _GASTO, Color.TERRACOTA, Icono.COMIDA),
    ("Mercado", _GASTO, Color.SALVIA, Icono.MERCADO),
    ("Transporte", _GASTO, Color.CIELO, Icono.TRANSPORTE),
    ("Hogar", _GASTO, Color.OCRE, Icono.HOGAR),
    ("Servicios", _GASTO, Color.DURAZNO, Icono.SERVICIOS),
    ("Salud", _GASTO, Color.CIRUELA, Icono.SALUD),
    ("Educación", _GASTO, Color.LAVANDA, Icono.EDUCACION),
    ("Ocio", _GASTO, Color.MALVA, Icono.OCIO),
    ("Ropa", _GASTO, Color.PIZARRA, Icono.ROPA),
    ("Salario", _INGRESO, Color.PETROLEO, Icono.TRABAJO),
    ("Ingresos extra", _INGRESO, Color.MUSGO, Icono.EXTRA),
    ("Ventas", _INGRESO, Color.DURAZNO, Icono.VENTAS),
    ("Inversiones", _INGRESO, Color.CIELO, Icono.INVERSIONES),
]


def crear_si_es_la_primera_vez(sesion: Session, usuario_id: UUID) -> None:
    """Crea las predefinidas que le falten al usuario, una sola vez en su vida."""
    # La marca va primero y en la misma transacción: de dos peticiones simultáneas, la
    # segunda espera a la primera y no inserta nada.
    nueva = sesion.scalar(
        insert(CategoriasIniciales)
        .values(usuario_id=usuario_id)
        .on_conflict_do_nothing()
        .returning(CategoriasIniciales.usuario_id)
    )
    if nueva is None:
        return
    # `on_conflict_do_nothing`: si ya tenía una con ese nombre, se queda la suya.
    sesion.execute(
        insert(Categoria)
        .values(
            [
                {"usuario_id": usuario_id, "nombre": n, "tipo": t, "color": c, "icono": i}
                for n, t, c, i in PREDEFINIDAS
            ]
        )
        .on_conflict_do_nothing()
    )
    sesion.commit()
