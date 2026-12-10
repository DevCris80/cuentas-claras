from datetime import timedelta
from uuid import UUID

import sqlalchemy as sa
from fastapi import APIRouter, HTTPException, status
from sqlalchemy.orm import Session

from cuentas_claras_api.auth import Usuario, UsuarioActual
from cuentas_claras_api.bolsillos import calculo
from cuentas_claras_api.bolsillos.consultas import ciclo_actual
from cuentas_claras_api.bolsillos.peticiones import (
    BolsilloEditado,
    BolsilloNuevo,
    CierreDeCiclo,
    RecargaNueva,
)
from cuentas_claras_api.bolsillos.respuestas import (
    BolsilloDetalle,
    BolsilloLeido,
    CicloLeido,
    EstadoDeCiclo,
    RecargaLeida,
)
from cuentas_claras_api.bolsillos.tablas import Bolsillo, Ciclo, CuentaSugerida, Recarga
from cuentas_claras_api.categorias.tablas import Categoria, TipoDeCategoria
from cuentas_claras_api.comun.propios import propio
from cuentas_claras_api.cuentas.tablas import Cuenta
from cuentas_claras_api.db import Sesion
from cuentas_claras_api.movimientos.tablas import Movimiento

router = APIRouter(prefix="/bolsillos", tags=["bolsillos"])


def _bolsillo_del_usuario(
    sesion: Session, usuario: Usuario, bolsillo_id: UUID, *, bloquear: bool = False
) -> Bolsillo:
    return propio(
        sesion, Bolsillo, usuario, bolsillo_id, "El bolsillo no existe", bloquear=bloquear
    )


def _resumenes(sesion: Session, bolsillo_id: UUID) -> list[CicloLeido]:
    """Los `Ciclo`s del `Bolsillo`, del más antiguo al actual.

    El arrastre es lo disponible del anterior calculado ahora: lo que cambie en un `Ciclo`
    cerrado llega a los siguientes.
    """
    ciclos = sesion.scalars(
        sa.select(Ciclo).where(Ciclo.bolsillo_id == bolsillo_id).order_by(Ciclo.fecha_inicio)
    )
    recargas = sesion.execute(
        sa.select(Recarga.ciclo_id, Recarga.monto)
        .join(Ciclo, Ciclo.id == Recarga.ciclo_id)
        .where(Ciclo.bolsillo_id == bolsillo_id)
    ).all()
    gastos = sesion.execute(
        sa.select(Movimiento.fecha, Movimiento.monto).where(
            Movimiento.bolsillo_id == bolsillo_id,
            Movimiento.tipo == TipoDeCategoria.GASTO,
        )
    ).all()
    resumenes: list[CicloLeido] = []
    for ciclo in ciclos:
        resumenes.append(
            calculo.ciclo(
                ciclo.fecha_inicio,
                ciclo.fecha_cierre,
                resumenes[-1].disponible if ciclo.arrastra and resumenes else calculo.CERO,
                [monto for ciclo_id, monto in recargas if ciclo_id == ciclo.id],
                [(fecha, monto) for fecha, monto in gastos],
            )
        )
    return resumenes


def _leido(sesion: Session, bolsillo: Bolsillo) -> BolsilloLeido:
    cuenta_ids = sesion.scalars(
        sa.select(CuentaSugerida.cuenta_id)
        .where(CuentaSugerida.bolsillo_id == bolsillo.id)
        .order_by(CuentaSugerida.cuenta_id)
    )
    return BolsilloLeido(
        id=bolsillo.id,
        nombre=bolsillo.nombre,
        categoria_id=bolsillo.categoria_id,
        color=bolsillo.color,
        cuenta_ids=list(cuenta_ids),
        ciclo=_resumenes(sesion, bolsillo.id)[-1],
    )


def _sugerir_cuentas(sesion: Session, bolsillo: Bolsillo, cuenta_ids: list[UUID]) -> None:
    """Reemplaza las `Cuenta`s sugeridas, o 422 si alguna no es del usuario."""
    pedidas = set(cuenta_ids)
    propias = set(
        sesion.scalars(
            sa.select(Cuenta.id).where(
                Cuenta.usuario_id == bolsillo.usuario_id, Cuenta.id.in_(pedidas)
            )
        )
    )
    if pedidas != propias:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "Una de las cuentas sugeridas no existe"
        )
    sesion.execute(sa.delete(CuentaSugerida).where(CuentaSugerida.bolsillo_id == bolsillo.id))
    sesion.add_all(
        CuentaSugerida(bolsillo_id=bolsillo.id, cuenta_id=c, usuario_id=bolsillo.usuario_id)
        for c in pedidas
    )


def _recargar(sesion: Session, ciclo: Ciclo, datos: RecargaNueva) -> None:
    sesion.add(Recarga(usuario_id=ciclo.usuario_id, ciclo_id=ciclo.id, **datos.model_dump()))


@router.post("", status_code=status.HTTP_201_CREATED)
def crear_bolsillo(datos: BolsilloNuevo, usuario: UsuarioActual, sesion: Sesion) -> BolsilloLeido:
    """Crea un `Bolsillo` sobre una `Categoría` de gasto y abre su primer `Ciclo`."""
    categoria = sesion.get(Categoria, datos.categoria_id)
    if categoria is None or categoria.usuario_id != usuario.id:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "La categoría del bolsillo no existe"
        )
    if categoria.tipo != TipoDeCategoria.GASTO:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "Solo las categorías de gasto pueden tener bolsillos",
        )
    bolsillo = Bolsillo(
        usuario_id=usuario.id,
        categoria_id=categoria.id,
        nombre=datos.nombre,
        color=datos.color,
    )
    sesion.add(bolsillo)
    sesion.flush()
    _sugerir_cuentas(sesion, bolsillo, datos.cuenta_ids)
    ciclo = Ciclo(
        usuario_id=usuario.id,
        bolsillo_id=bolsillo.id,
        fecha_inicio=datos.fecha_inicio,
    )
    sesion.add(ciclo)
    sesion.flush()
    if datos.recarga_inicial is not None:
        _recargar(
            sesion, ciclo, RecargaNueva(monto=datos.recarga_inicial, fecha=datos.fecha_inicio)
        )
    sesion.commit()
    return _leido(sesion, bolsillo)


@router.get("")
def listar_bolsillos(usuario: UsuarioActual, sesion: Sesion) -> list[BolsilloLeido]:
    """Los `Bolsillo`s del usuario con su `Ciclo` actual, del más antiguo al más reciente."""
    bolsillos = sesion.scalars(
        sa.select(Bolsillo)
        .where(Bolsillo.usuario_id == usuario.id)
        .order_by(Bolsillo.fecha_creacion, Bolsillo.id)
    )
    # shortcut: cuatro consultas por Bolsillo; agrupar si llegan a ser decenas.
    return [_leido(sesion, b) for b in bolsillos]


@router.get("/alertas")
def listar_alertas_de_bolsillos(usuario: UsuarioActual, sesion: Sesion) -> list[BolsilloLeido]:
    """Los `Bolsillo`s cuyo `Ciclo` actual está `cerca` o `agotado`, del más consumido al menos."""
    en_alerta = [
        b
        for b in listar_bolsillos(usuario, sesion)
        # Sin cupo ni gastos es un `Bolsillo` por estrenar, no uno agotado.
        if b.ciclo.estado != EstadoDeCiclo.BIEN and (b.ciclo.cupo or b.ciclo.consumido)
    ]
    return sorted(en_alerta, key=lambda b: b.ciclo.porcentaje, reverse=True)


@router.get("/{bolsillo_id}")
def leer_bolsillo(bolsillo_id: UUID, usuario: UsuarioActual, sesion: Sesion) -> BolsilloDetalle:
    """Un `Bolsillo` con su `Ciclo` actual y los cerrados."""
    bolsillo = _bolsillo_del_usuario(sesion, usuario, bolsillo_id)
    recargas = sesion.scalars(
        sa.select(Recarga)
        .where(Recarga.ciclo_id == ciclo_actual(sesion, bolsillo.id).id)
        .order_by(Recarga.fecha.desc(), Recarga.fecha_creacion.desc())
    )
    return BolsilloDetalle(
        **_leido(sesion, bolsillo).model_dump(),
        recargas=[RecargaLeida.model_validate(r, from_attributes=True) for r in recargas],
        historial=_resumenes(sesion, bolsillo.id)[-2::-1],
    )


@router.patch("/{bolsillo_id}")
def editar_bolsillo(
    bolsillo_id: UUID, datos: BolsilloEditado, usuario: UsuarioActual, sesion: Sesion
) -> BolsilloLeido:
    """Cambia el nombre, el color o las `Cuenta`s sugeridas; lo que no se envía no cambia."""
    bolsillo = _bolsillo_del_usuario(sesion, usuario, bolsillo_id, bloquear=True)
    if datos.nombre is not None:
        bolsillo.nombre = datos.nombre
    if datos.color is not None:
        bolsillo.color = datos.color
    if datos.cuenta_ids is not None:
        _sugerir_cuentas(sesion, bolsillo, datos.cuenta_ids)
    sesion.commit()
    return _leido(sesion, bolsillo)


@router.delete("/{bolsillo_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_bolsillo(bolsillo_id: UUID, usuario: UsuarioActual, sesion: Sesion) -> None:
    """Elimina un `Bolsillo` con sus `Ciclo`s y recargas. Sus `Movimiento`s quedan sin vínculo."""
    sesion.delete(_bolsillo_del_usuario(sesion, usuario, bolsillo_id))
    sesion.commit()


@router.post("/{bolsillo_id}/recargas", status_code=status.HTTP_201_CREATED)
def recargar_bolsillo(
    bolsillo_id: UUID, datos: RecargaNueva, usuario: UsuarioActual, sesion: Sesion
) -> BolsilloLeido:
    """Amplía el cupo del `Ciclo` actual."""
    # Bloqueado: una recarga no puede colarse en un `Ciclo` que otra petición está cerrando.
    bolsillo = _bolsillo_del_usuario(sesion, usuario, bolsillo_id, bloquear=True)
    _recargar(sesion, ciclo_actual(sesion, bolsillo.id), datos)
    sesion.commit()
    return _leido(sesion, bolsillo)


@router.delete("/{bolsillo_id}/recargas/{recarga_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_recarga(
    bolsillo_id: UUID, recarga_id: UUID, usuario: UsuarioActual, sesion: Sesion
) -> None:
    """Elimina una recarga del `Ciclo` actual. Las de `Ciclo`s cerrados quedan fijas."""
    bolsillo = _bolsillo_del_usuario(sesion, usuario, bolsillo_id, bloquear=True)
    recarga = sesion.get(Recarga, recarga_id)
    if recarga is None or recarga.ciclo_id != ciclo_actual(sesion, bolsillo.id).id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "La recarga no está en el ciclo actual")
    if recarga.movimiento_id is not None:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Esta recarga viene de un ingreso: edita o elimina ese ingreso",
        )
    sesion.delete(recarga)
    sesion.commit()


@router.post("/{bolsillo_id}/cierres", status_code=status.HTTP_201_CREATED)
def cerrar_ciclo(
    bolsillo_id: UUID, datos: CierreDeCiclo, usuario: UsuarioActual, sesion: Sesion
) -> BolsilloLeido:
    """Cierra el `Ciclo` actual y abre el siguiente al día siguiente.

    Con `arrastrar`, lo disponible (sobrante o faltante) pasa al nuevo.
    """
    bolsillo = _bolsillo_del_usuario(sesion, usuario, bolsillo_id, bloquear=True)
    actual = ciclo_actual(sesion, bolsillo.id)
    if datos.fecha_cierre < actual.fecha_inicio:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            f"El ciclo actual empieza el {actual.fecha_inicio:%d/%m/%y}: no se puede cerrar antes",
        )
    actual.fecha_cierre = datos.fecha_cierre
    # Antes de insertar el nuevo: solo puede haber un `Ciclo` abierto por `Bolsillo`.
    sesion.flush()
    nuevo = Ciclo(
        usuario_id=usuario.id,
        bolsillo_id=bolsillo.id,
        fecha_inicio=datos.fecha_cierre + timedelta(days=1),
        arrastra=datos.arrastrar,
    )
    sesion.add(nuevo)
    sesion.flush()
    # Cerrando con fecha pasada, las recargas posteriores son del `Ciclo` nuevo, como los gastos.
    sesion.execute(
        sa.update(Recarga)
        .where(Recarga.ciclo_id == actual.id, Recarga.fecha > datos.fecha_cierre)
        .values(ciclo_id=nuevo.id)
    )
    sesion.commit()
    return _leido(sesion, bolsillo)
