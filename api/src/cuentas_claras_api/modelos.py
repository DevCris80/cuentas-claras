"""Tablas de negocio. Todas llevan `usuario_id`: el id del usuario en Supabase Auth."""

from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from uuid import UUID, uuid4

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from cuentas_claras_api.db import Base

__all__ = [
    "CATEGORIA_NOMBRE_UNICO",
    "Abono",
    "Base",
    "COLOR_POR_DEFECTO",
    "ICONO_POR_DEFECTO",
    "Categoria",
    "CategoriasIniciales",
    "Color",
    "Cuenta",
    "Icono",
    "LimiteDePresupuesto",
    "MetaDeAhorro",
    "Movimiento",
    "PRESUPUESTO_UNICO",
    "Presupuesto",
    "TipoDeCategoria",
    "TipoDeCuenta",
    "Transferencia",
]


class Color(StrEnum):
    """Paleta base de `Categoría`s y `Cuenta`s (`docs/diseno.md`).

    Son nombres, no hex: el tono de cada uno en claro y en oscuro vive en `web/src/index.css`.
    """

    PIZARRA = "pizarra"
    MALVA = "malva"
    SALVIA = "salvia"
    TERRACOTA = "terracota"
    OCRE = "ocre"
    LAVANDA = "lavanda"
    CIRUELA = "ciruela"
    MUSGO = "musgo"
    CIELO = "cielo"
    DURAZNO = "durazno"
    PETROLEO = "petroleo"
    GRAFITO = "grafito"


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


COLOR_POR_DEFECTO = Color.PIZARRA
ICONO_POR_DEFECTO = Icono.ETIQUETA


def _texto(enum: type[StrEnum]) -> sa.Enum:
    """Un enum guardado como texto, no como enum nativo: sumarle valores no exige migrar."""
    return sa.Enum(
        enum, native_enum=False, length=20, values_callable=lambda e: [m.value for m in e]
    )


class TipoDeCuenta(StrEnum):
    DIGITAL = "digital"
    EFECTIVO = "efectivo"


class Cuenta(Base):
    """Origen o destino real del dinero. Su saldo no se guarda: se calcula (ver `saldos.py`)."""

    __tablename__ = "cuenta"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    usuario_id: Mapped[UUID] = mapped_column(index=True)
    nombre: Mapped[str] = mapped_column(sa.String(80))
    # Columna discriminadora, guardada como texto y no como enum nativo de Postgres:
    # la Fase 2 le suma `Deuda` como un valor más sin migrar la tabla (ADR-0001).
    tipo: Mapped[TipoDeCuenta] = mapped_column(_texto(TipoDeCuenta))
    saldo_inicial: Mapped[Decimal] = mapped_column(sa.Numeric(14, 2))
    fecha_saldo_inicial: Mapped[date] = mapped_column(sa.Date)
    # Con valor por defecto en la base: la API anterior sigue creando Cuentas durante el despliegue.
    # Texto libre y no el enum: también guarda colores propios en hex.
    color: Mapped[str] = mapped_column(
        sa.String(20), default=COLOR_POR_DEFECTO, server_default=COLOR_POR_DEFECTO.value
    )
    fecha_creacion: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )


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
    tipo: Mapped[TipoDeCategoria] = mapped_column(_texto(TipoDeCategoria))
    # Texto libre y no el enum: también guarda colores propios en hex.
    color: Mapped[str] = mapped_column(
        sa.String(20), default=COLOR_POR_DEFECTO, server_default=COLOR_POR_DEFECTO.value
    )
    icono: Mapped[Icono] = mapped_column(
        _texto(Icono), default=ICONO_POR_DEFECTO, server_default=ICONO_POR_DEFECTO.value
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


class Movimiento(Base):
    """Ingreso o gasto individual, de una `Cuenta` y clasificado con una `Categoría`."""

    __tablename__ = "movimiento"
    __table_args__ = (sa.CheckConstraint("monto > 0", name="ck_movimiento_monto_positivo"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    usuario_id: Mapped[UUID] = mapped_column(index=True)
    # RESTRICT: una `Cuenta` o `Categoría` con Movimientos no se puede eliminar (409).
    cuenta_id: Mapped[UUID] = mapped_column(
        sa.ForeignKey(Cuenta.id, ondelete="RESTRICT"), index=True
    )
    categoria_id: Mapped[UUID] = mapped_column(
        sa.ForeignKey(Categoria.id, ondelete="RESTRICT"), index=True
    )
    # Redundante con `Categoria.tipo` (la API exige que coincidan): evita el join en
    # cada listado, saldo y reporte.
    tipo: Mapped[TipoDeCategoria] = mapped_column(_texto(TipoDeCategoria))
    monto: Mapped[Decimal] = mapped_column(sa.Numeric(14, 2))
    fecha: Mapped[date] = mapped_column(sa.Date)
    descripcion: Mapped[str] = mapped_column(sa.String(200), default="")
    fecha_creacion: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )


class Transferencia(Base):
    """Traslado de dinero entre dos `Cuenta`s del mismo `Usuario` (ADR-0004).

    No lleva `Categoría`: no es ingreso ni gasto, solo cambia el saldo de ambas `Cuenta`s.
    """

    __tablename__ = "transferencia"
    __table_args__ = (
        sa.CheckConstraint("monto > 0", name="ck_transferencia_monto_positivo"),
        sa.CheckConstraint(
            "cuenta_origen_id <> cuenta_destino_id", name="ck_transferencia_cuentas_distintas"
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    usuario_id: Mapped[UUID] = mapped_column(index=True)
    # RESTRICT: una `Cuenta` con `Transferencia`s no se puede eliminar (la API responde 409).
    cuenta_origen_id: Mapped[UUID] = mapped_column(
        sa.ForeignKey(Cuenta.id, ondelete="RESTRICT"), index=True
    )
    cuenta_destino_id: Mapped[UUID] = mapped_column(
        sa.ForeignKey(Cuenta.id, ondelete="RESTRICT"), index=True
    )
    monto: Mapped[Decimal] = mapped_column(sa.Numeric(14, 2))
    fecha: Mapped[date] = mapped_column(sa.Date)
    descripcion: Mapped[str] = mapped_column(sa.String(200), default="")
    fecha_creacion: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )


# Nombre de la restricción única de `presupuesto`: la API la reconoce para responder 409.
PRESUPUESTO_UNICO = "uq_presupuesto_usuario_categoria"


class Presupuesto(Base):
    """Límite de gasto mensual de una `Categoría` de gasto. Sus límites van aparte, por mes."""

    __tablename__ = "presupuesto"
    __table_args__ = (sa.UniqueConstraint("usuario_id", "categoria_id", name=PRESUPUESTO_UNICO),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    usuario_id: Mapped[UUID] = mapped_column(index=True)
    # CASCADE: eliminar una `Categoría` sin Movimientos se lleva su `Presupuesto`.
    categoria_id: Mapped[UUID] = mapped_column(
        sa.ForeignKey(Categoria.id, ondelete="CASCADE"), index=True
    )
    fecha_creacion: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )


class LimiteDePresupuesto(Base):
    """El límite que rige desde `mes` (su día 1) hasta que haya otro posterior."""

    __tablename__ = "limite_de_presupuesto"
    __table_args__ = (sa.CheckConstraint("limite > 0", name="ck_limite_de_presupuesto_positivo"),)

    presupuesto_id: Mapped[UUID] = mapped_column(
        sa.ForeignKey(Presupuesto.id, ondelete="CASCADE"), primary_key=True
    )
    mes: Mapped[date] = mapped_column(sa.Date, primary_key=True)
    usuario_id: Mapped[UUID] = mapped_column(index=True)
    limite: Mapped[Decimal] = mapped_column(sa.Numeric(14, 2))


class MetaDeAhorro(Base):
    """Objetivo de ahorro con monto y fecha objetivo opcional; avanza solo con sus `Abono`s."""

    __tablename__ = "meta_de_ahorro"
    __table_args__ = (
        sa.CheckConstraint("monto_objetivo > 0", name="ck_meta_de_ahorro_monto_positivo"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    usuario_id: Mapped[UUID] = mapped_column(index=True)
    nombre: Mapped[str] = mapped_column(sa.String(80))
    monto_objetivo: Mapped[Decimal] = mapped_column(sa.Numeric(14, 2))
    fecha_objetivo: Mapped[date | None] = mapped_column(sa.Date)
    color: Mapped[str] = mapped_column(
        sa.String(20), default=COLOR_POR_DEFECTO, server_default=COLOR_POR_DEFECTO.value
    )
    fecha_creacion: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )


class Abono(Base):
    """Dinero apartado para una `MetaDeAhorro` (negativo si se retira); no toca saldos reales."""

    __tablename__ = "abono"
    __table_args__ = (sa.CheckConstraint("monto <> 0", name="ck_abono_monto_distinto_de_cero"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    usuario_id: Mapped[UUID] = mapped_column(index=True)
    # CASCADE: eliminar una `MetaDeAhorro` se lleva sus `Abono`s.
    meta_id: Mapped[UUID] = mapped_column(
        sa.ForeignKey(MetaDeAhorro.id, ondelete="CASCADE"), index=True
    )
    monto: Mapped[Decimal] = mapped_column(sa.Numeric(14, 2))
    fecha: Mapped[date] = mapped_column(sa.Date)
    nota: Mapped[str] = mapped_column(sa.String(200), default="")
    fecha_creacion: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now()
    )
