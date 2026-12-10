"""Tablas de las `Categoría`s. Todas llevan `usuario_id`: el id del usuario en Supabase Auth."""

from datetime import datetime
from enum import StrEnum
from uuid import UUID, uuid4

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from cuentas_claras_api.comun.tablas import COLOR_POR_DEFECTO, enum_como_texto
from cuentas_claras_api.db import Base


class Icono(StrEnum):
    """Íconos que puede llevar una `Categoría`: cada uno es un ícono de lucide en el frontend."""

    ETIQUETA = "etiqueta"
    COMIDA = "comida"
    MERCADO = "mercado"
    TRANSPORTE = "transporte"
    HOGAR = "hogar"
    SERVICIOS = "servicios"
    SALUD = "salud"
    EDUCACION = "educacion"
    OCIO = "ocio"
    ROPA = "ropa"
    REGALOS = "regalos"
    TRABAJO = "trabajo"
    AHORRO = "ahorro"
    FAMILIA = "familia"
    MASCOTAS = "mascotas"
    VIAJES = "viajes"
    EXTRA = "extra"
    VENTAS = "ventas"
    INVERSIONES = "inversiones"


ICONO_POR_DEFECTO = Icono.ETIQUETA


# Nombre del índice único de `categoria`: la API lo reconoce para responder 409.
CATEGORIA_NOMBRE_UNICO = "uq_categoria_usuario_tipo_nombre"


class TipoDeCategoria(StrEnum):
    INGRESO = "ingreso"
    GASTO = "gasto"


class Categoria(Base):
    """Etiqueta con la que el `Usuario` clasifica sus `Movimiento`s."""

    __tablename__ = "categoria"
    __table_args__ = (
        # El nombre es único por usuario y tipo, sin distinguir mayúsculas de minúsculas.
        sa.Index(
            CATEGORIA_NOMBRE_UNICO,
            "usuario_id",
            "tipo",
            sa.text("lower(nombre)"),
            unique=True,
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    usuario_id: Mapped[UUID] = mapped_column(index=True)
    nombre: Mapped[str] = mapped_column(sa.String(60))
    tipo: Mapped[TipoDeCategoria] = mapped_column(enum_como_texto(TipoDeCategoria))
    # Texto libre y no el enum: también guarda colores propios en hex.
    color: Mapped[str] = mapped_column(
        sa.String(20), default=COLOR_POR_DEFECTO, server_default=COLOR_POR_DEFECTO.value
    )
    icono: Mapped[Icono] = mapped_column(
        enum_como_texto(Icono), default=ICONO_POR_DEFECTO, server_default=ICONO_POR_DEFECTO.value
    )
    fecha_creacion: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )


class CategoriasIniciales(Base):
    """Marca de que al usuario ya se le crearon las predefinidas: las que borre no vuelven."""

    __tablename__ = "categorias_iniciales"

    usuario_id: Mapped[UUID] = mapped_column(primary_key=True)
    fecha_creacion: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )
