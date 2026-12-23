"""La propuesta de `Movimiento` y sus botones: completarla, confirmarla o cancelarla.

Todo es determinista: aquí no se llama al LLM.
"""

from collections.abc import Iterable
from datetime import UTC, datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from cuentas_claras_api.auth import Usuario
from cuentas_claras_api.categorias.tablas import Categoria
from cuentas_claras_api.cuentas.tablas import Cuenta
from cuentas_claras_api.movimientos.peticiones import MovimientoNuevo
from cuentas_claras_api.movimientos.servicios import crear_movimiento
from cuentas_claras_api.telegram.acciones import Accion, TipoDeAccion
from cuentas_claras_api.telegram.catalogo import categorias_del_usuario, cuentas_de_dinero
from cuentas_claras_api.telegram.cliente import Boton, Respuesta
from cuentas_claras_api.telegram.extraccion import PropuestaNormalizada
from cuentas_claras_api.telegram.tablas import BorradorTelegram, EstadoDeBorrador, VinculoTelegram
from cuentas_claras_api.telegram.textos import formatear_fecha, formatear_monto

VIGENCIA_DEL_BORRADOR = timedelta(hours=24)
# Telegram admite 100 botones por mensaje; se deja sitio para los de abajo.
MAXIMO_DE_OPCIONES = 90

BOTON_INVALIDO = Respuesta("Ese botón ya no es válido.")
OPCION_INVALIDA = "Esa opción ya no es válida."
VENCIDO = Respuesta("Esa propuesta ya venció. Envía el mensaje de nuevo.")
CANCELADO = Respuesta("Listo, descarté la propuesta.")
SIN_CUENTAS = "Crea una cuenta digital o de efectivo en la app para registrar movimientos aquí."

RESPUESTA_AL_CERRADO = {
    EstadoDeBorrador.CONFIRMADO: Respuesta("Ese movimiento ya se registró."),
    EstadoDeBorrador.CANCELADO: Respuesta("Esa propuesta ya se canceló."),
    EstadoDeBorrador.EXPIRADO: VENCIDO,
}


def _boton(texto: str, borrador: BorradorTelegram, tipo: TipoDeAccion, valor: str = "") -> Boton:
    return Boton(texto, Accion(tipo, borrador.id, valor).datos())


def _opciones(
    borrador: BorradorTelegram, tipo: TipoDeAccion, registros: Iterable[Cuenta | Categoria]
) -> list[list[Boton]]:
    """Dos botones por fila, y `Cancelar` al final."""
    botones = [_boton(r.nombre, borrador, tipo, r.id.hex) for r in registros][:MAXIMO_DE_OPCIONES]
    filas = [botones[i : i + 2] for i in range(0, len(botones), 2)]
    return [*filas, [_boton("Cancelar", borrador, TipoDeAccion.CANCELAR)]]


def _resumen(borrador: BorradorTelegram, cuenta: Cuenta, categoria: Categoria) -> str:
    assert borrador.tipo is not None and borrador.monto is not None and borrador.fecha is not None
    lineas = [
        f"{borrador.tipo.capitalize()} de {formatear_monto(borrador.monto)}",
        f"Cuenta: {cuenta.nombre}",
        f"Categoría: {categoria.nombre}",
        f"Fecha: {formatear_fecha(borrador.fecha)}",
    ]
    if borrador.descripcion:
        lineas.append(f"Descripción: {borrador.descripcion}")
    return "\n".join(lineas)


def _presentar(sesion: Session, borrador: BorradorTelegram, aviso: str = "") -> Respuesta:
    """Pide lo que falta o, si está completo, muestra el resumen para confirmar."""
    assert borrador.tipo is not None and borrador.monto is not None
    prefijo = f"{aviso}\n\n" if aviso else ""
    que_es = f"{borrador.tipo.capitalize()} de {formatear_monto(borrador.monto)}."
    cuenta = sesion.get(Cuenta, borrador.cuenta_id) if borrador.cuenta_id else None
    if cuenta is None:
        borrador.estado = EstadoDeBorrador.INCOMPLETO
        cuentas = cuentas_de_dinero(sesion, borrador.usuario_id)
        if not cuentas:
            return Respuesta(prefijo + SIN_CUENTAS)
        return Respuesta(
            f"{prefijo}{que_es} Elige la cuenta:",
            _opciones(borrador, TipoDeAccion.ELEGIR_CUENTA, cuentas),
        )
    categoria = sesion.get(Categoria, borrador.categoria_id) if borrador.categoria_id else None
    if categoria is None:
        borrador.estado = EstadoDeBorrador.INCOMPLETO
        categorias = categorias_del_usuario(sesion, borrador.usuario_id, borrador.tipo)
        if not categorias:
            return Respuesta(f"{prefijo}Crea una categoría de {borrador.tipo} en la app.")
        return Respuesta(
            f"{prefijo}{que_es} Elige la categoría:",
            _opciones(borrador, TipoDeAccion.ELEGIR_CATEGORIA, categorias),
        )
    borrador.estado = EstadoDeBorrador.PENDIENTE
    return Respuesta(
        prefijo + _resumen(borrador, cuenta, categoria),
        [
            [
                _boton("Confirmar", borrador, TipoDeAccion.CONFIRMAR),
                _boton("Cancelar", borrador, TipoDeAccion.CANCELAR),
            ]
        ],
    )


def proponer(
    sesion: Session, vinculo: VinculoTelegram, propuesta: PropuestaNormalizada, mensaje: str
) -> Respuesta:
    """Guarda la propuesta como borrador. No crea ningún `Movimiento`."""
    borrador = BorradorTelegram(
        usuario_id=vinculo.usuario_id,
        chat_id=vinculo.chat_id,
        estado=EstadoDeBorrador.INCOMPLETO,
        mensaje_original=mensaje,
        expira_en=datetime.now(UTC) + VIGENCIA_DEL_BORRADOR,
        **propuesta.model_dump(),
    )
    sesion.add(borrador)
    # Los botones necesitan su id.
    sesion.flush()
    return _presentar(sesion, borrador)


def _confirmar(sesion: Session, borrador: BorradorTelegram) -> Respuesta:
    propuesta = _presentar(sesion, borrador)
    if borrador.estado != EstadoDeBorrador.PENDIENTE:
        return propuesta
    datos = MovimientoNuevo.model_validate(borrador, from_attributes=True)
    try:
        # Savepoint: si la regla de negocio lo rechaza, el borrador sigue vivo.
        with sesion.begin_nested():
            movimiento = crear_movimiento(
                sesion, Usuario(id=borrador.usuario_id, email=None), datos, commit=False
            )
    except HTTPException as error:
        return _presentar(sesion, borrador, f"No se pudo registrar: {error.detail}.")
    borrador.estado = EstadoDeBorrador.CONFIRMADO
    borrador.movimiento_id = movimiento.id
    return Respuesta(f"Registrado.\n\n{propuesta.texto}")


def _elegir(sesion: Session, borrador: BorradorTelegram, accion: Accion) -> Respuesta:
    """Pone la `Cuenta` o `Categoría` pulsada, si el bot se la habría ofrecido a este usuario."""
    if accion.tipo is TipoDeAccion.ELEGIR_CUENTA:
        opciones = {c.id for c in cuentas_de_dinero(sesion, borrador.usuario_id)}
        campo = "cuenta_id"
    else:
        categorias = categorias_del_usuario(sesion, borrador.usuario_id, borrador.tipo)
        opciones = {c.id for c in categorias}
        campo = "categoria_id"
    elegido = accion.valor_como_id()
    if elegido not in opciones:
        return _presentar(sesion, borrador, OPCION_INVALIDA)
    setattr(borrador, campo, elegido)
    return _presentar(sesion, borrador)


def pulsar(sesion: Session, vinculo: VinculoTelegram, datos: str | None) -> Respuesta:
    """Aplica el botón pulsado sobre un borrador de este chat y de su usuario."""
    accion = Accion.leer(datos)
    if accion is None:
        return BOTON_INVALIDO
    # Bloqueado: de dos pulsaciones simultáneas, la segunda ve el estado que dejó la primera.
    borrador = sesion.scalar(
        select(BorradorTelegram)
        .where(
            BorradorTelegram.id == accion.borrador_id,
            BorradorTelegram.chat_id == vinculo.chat_id,
            BorradorTelegram.usuario_id == vinculo.usuario_id,
        )
        .with_for_update()
    )
    if borrador is None:
        return BOTON_INVALIDO
    if borrador.estado in RESPUESTA_AL_CERRADO:
        return RESPUESTA_AL_CERRADO[borrador.estado]
    if borrador.expira_en <= datetime.now(UTC):
        borrador.estado = EstadoDeBorrador.EXPIRADO
        return VENCIDO
    if accion.tipo is TipoDeAccion.CONFIRMAR:
        return _confirmar(sesion, borrador)
    if accion.tipo is TipoDeAccion.CANCELAR:
        borrador.estado = EstadoDeBorrador.CANCELADO
        return CANCELADO
    return _elegir(sesion, borrador, accion)
