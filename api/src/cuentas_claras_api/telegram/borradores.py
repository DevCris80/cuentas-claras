"""La propuesta de `Movimiento` y sus botones: completarla, corregirla, confirmarla o cancelarla.

Sirve igual para corregir un `Movimiento` que el bot ya registró. Todo es determinista: aquí
no se llama al LLM.
"""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from typing import Any
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from cuentas_claras_api.auth import Usuario
from cuentas_claras_api.categorias.tablas import Categoria, TipoDeCategoria
from cuentas_claras_api.cuentas.tablas import Cuenta
from cuentas_claras_api.movimientos.peticiones import MovimientoEditado, MovimientoNuevo
from cuentas_claras_api.movimientos.servicios import crear_movimiento, modificar_movimiento
from cuentas_claras_api.movimientos.tablas import Movimiento
from cuentas_claras_api.telegram.acciones import Accion, Campo, TipoDeAccion
from cuentas_claras_api.telegram.catalogo import categorias_del_usuario, cuentas_de_dinero
from cuentas_claras_api.telegram.cliente import Boton, Respuesta
from cuentas_claras_api.telegram.extraccion import PropuestaNormalizada
from cuentas_claras_api.telegram.limites import bloquear_chat
from cuentas_claras_api.telegram.parsers import (
    parsear_descripcion,
    parsear_fecha,
    parsear_monto_cop,
)
from cuentas_claras_api.telegram.tablas import BorradorTelegram, EstadoDeBorrador, VinculoTelegram
from cuentas_claras_api.telegram.textos import formatear_fecha, formatear_monto

VIGENCIA_DEL_BORRADOR = timedelta(hours=24)
# Telegram admite 100 botones por mensaje; se deja sitio para los de abajo.
MAXIMO_DE_OPCIONES = 90
MOVIMIENTOS_CORREGIBLES = 10

BOTON_INVALIDO = Respuesta("Ese botón ya no es válido.")
OPCION_INVALIDA = "Esa opción ya no es válida."
VENCIDO = Respuesta("Esa propuesta ya venció. Envía el mensaje de nuevo.")
CANCELADO = Respuesta("Listo, descarté la propuesta.")
EDICION_CANCELADA = Respuesta("Listo, el movimiento quedó como estaba.")
SIN_CUENTAS = "Crea una cuenta digital o de efectivo en la app para registrar movimientos aquí."
YA_NO_EXISTE = Respuesta("Ese movimiento ya no existe.")
MUY_ANTIGUO = Respuesta(
    f"Aquí solo se corrigen los últimos {MOVIMIENTOS_CORREGIBLES} movimientos registrados por "
    "Telegram. Edita este en la app."
)

NOMBRE_DEL_CAMPO = {
    Campo.MONTO: "Monto",
    Campo.CUENTA: "Cuenta",
    Campo.CATEGORIA: "Categoría",
    Campo.TIPO: "Tipo",
    Campo.FECHA: "Fecha",
    Campo.DESCRIPCION: "Descripción",
}
# Los que se escriben; los demás se eligen con botones.
COMO_ESCRIBIR = {
    Campo.MONTO: "Escribe el monto (por ejemplo: 18000, 25.500 o 18k):",
    Campo.FECHA: "Escribe la fecha (por ejemplo: hoy, ayer o 15/04/2026):",
    Campo.DESCRIPCION: "Escribe la descripción, o «-» para dejarla vacía:",
}


@dataclass(frozen=True)
class _Valores:
    """Cómo queda el `Movimiento` si se confirma el borrador."""

    tipo: TipoDeCategoria
    monto: Decimal
    fecha: date
    descripcion: str
    cuenta: Cuenta | None
    # `None` también si la que hay no es del tipo del movimiento.
    categoria: Categoria | None


def _valores(sesion: Session, borrador: BorradorTelegram) -> _Valores | None:
    """Lo del borrador y, en una edición, lo que no cambia. `None` si el `Movimiento` no existe."""
    original = None
    if borrador.es_edicion:
        original = (
            sesion.get(Movimiento, borrador.movimiento_id) if borrador.movimiento_id else None
        )
        if original is None:
            return None

    def valor(campo: str) -> Any:
        propio = getattr(borrador, campo)
        return getattr(original, campo) if propio is None and original is not None else propio

    tipo = valor("tipo")
    cuenta_id, categoria_id = valor("cuenta_id"), valor("categoria_id")
    categoria = sesion.get(Categoria, categoria_id) if categoria_id else None
    return _Valores(
        tipo=tipo,
        monto=valor("monto"),
        fecha=valor("fecha"),
        descripcion=valor("descripcion") or "",
        cuenta=sesion.get(Cuenta, cuenta_id) if cuenta_id else None,
        categoria=categoria if categoria is not None and categoria.tipo == tipo else None,
    )


def _boton(texto: str, borrador: BorradorTelegram, tipo: TipoDeAccion, valor: str = "") -> Boton:
    return Boton(texto, Accion(tipo, borrador.id, valor).datos())


def _de_a_dos(botones: Sequence[Boton]) -> list[Sequence[Boton]]:
    return [botones[i : i + 2] for i in range(0, len(botones), 2)]


def _opciones(
    borrador: BorradorTelegram,
    tipo: TipoDeAccion,
    registros: Iterable[Cuenta | Categoria],
    salida: Boton,
) -> list[Sequence[Boton]]:
    botones = [_boton(r.nombre, borrador, tipo, r.id.hex) for r in registros]
    return [*_de_a_dos(botones[:MAXIMO_DE_OPCIONES]), [salida]]


def _elegir_cuenta(
    sesion: Session, borrador: BorradorTelegram, titulo: str, salida: Boton
) -> Respuesta:
    cuentas = cuentas_de_dinero(sesion, borrador.usuario_id)
    if not cuentas:
        return Respuesta(SIN_CUENTAS, [[salida]])
    botones = _opciones(borrador, TipoDeAccion.ELEGIR_CUENTA, cuentas, salida)
    return Respuesta(f"{titulo}Elige la cuenta:", botones)


def _elegir_categoria(
    sesion: Session, borrador: BorradorTelegram, tipo: TipoDeCategoria, titulo: str, salida: Boton
) -> Respuesta:
    categorias = categorias_del_usuario(sesion, borrador.usuario_id, tipo)
    if not categorias:
        return Respuesta(f"Crea una categoría de {tipo} en la app para continuar.", [[salida]])
    botones = _opciones(borrador, TipoDeAccion.ELEGIR_CATEGORIA, categorias, salida)
    return Respuesta(f"{titulo}Elige la categoría:", botones)


def _que_es(valores: _Valores) -> str:
    return f"{valores.tipo.capitalize()} de {formatear_monto(valores.monto)}"


def _resumen(valores: _Valores) -> str:
    assert valores.cuenta is not None and valores.categoria is not None
    lineas = [
        _que_es(valores),
        f"Cuenta: {valores.cuenta.nombre}",
        f"Categoría: {valores.categoria.nombre}",
        f"Fecha: {formatear_fecha(valores.fecha)}",
    ]
    if valores.descripcion:
        lineas.append(f"Descripción: {valores.descripcion}")
    return "\n".join(lineas)


def _presentar(
    sesion: Session, borrador: BorradorTelegram, aviso: str = "", *, corregir: bool = False
) -> Respuesta:
    """Pide lo que falta o, si está completo, muestra el resumen con lo que se puede hacer.

    Con `corregir`, y siempre en una edición, ofrece los campos.
    """
    borrador.campo_en_edicion = None
    valores = _valores(sesion, borrador)
    if valores is None:
        borrador.estado = EstadoDeBorrador.CANCELADO
        return YA_NO_EXISTE
    prefijo = f"{aviso}\n\n" if aviso else ""
    cancelar = _boton("Cancelar", borrador, TipoDeAccion.CANCELAR)
    titulo = f"{prefijo}{_que_es(valores)}. "
    borrador.estado = EstadoDeBorrador.INCOMPLETO
    if valores.cuenta is None:
        return _elegir_cuenta(sesion, borrador, titulo, cancelar)
    if valores.categoria is None:
        return _elegir_categoria(sesion, borrador, valores.tipo, titulo, cancelar)
    borrador.estado = EstadoDeBorrador.PENDIENTE
    confirmar = _boton(
        "Guardar cambios" if borrador.es_edicion else "Confirmar", borrador, TipoDeAccion.CONFIRMAR
    )
    resumen = prefijo + _resumen(valores)
    if corregir or borrador.es_edicion:
        campos = [
            _boton(nombre, borrador, TipoDeAccion.EDITAR_CAMPO, campo)
            for campo, nombre in NOMBRE_DEL_CAMPO.items()
        ]
        return Respuesta(
            f"{resumen}\n\n¿Qué quieres corregir?", [*_de_a_dos(campos), [confirmar, cancelar]]
        )
    return Respuesta(
        resumen, [[confirmar], [_boton("Corregir", borrador, TipoDeAccion.CORREGIR), cancelar]]
    )


def _nuevo(vinculo: VinculoTelegram, **campos) -> BorradorTelegram:
    return BorradorTelegram(
        usuario_id=vinculo.usuario_id,
        chat_id=vinculo.chat_id,
        estado=EstadoDeBorrador.INCOMPLETO,
        expira_en=datetime.now(UTC) + VIGENCIA_DEL_BORRADOR,
        **campos,
    )


def proponer(
    sesion: Session, vinculo: VinculoTelegram, propuesta: PropuestaNormalizada, mensaje: str
) -> Respuesta:
    """Guarda la propuesta como borrador. No crea ningún `Movimiento`."""
    borrador = _nuevo(vinculo, mensaje_original=mensaje, **propuesta.model_dump())
    sesion.add(borrador)
    # Los botones necesitan su id.
    sesion.flush()
    return _presentar(sesion, borrador)


def _es_corregible(sesion: Session, usuario_id: UUID, movimiento_id: UUID) -> bool:
    """Si es uno de los últimos `Movimiento`s que el bot registró para el usuario."""
    del_bot = select(BorradorTelegram.movimiento_id).where(
        BorradorTelegram.usuario_id == usuario_id,
        BorradorTelegram.estado == EstadoDeBorrador.CONFIRMADO,
    )
    ultimos = sesion.scalars(
        select(Movimiento.id)
        .where(Movimiento.usuario_id == usuario_id, Movimiento.id.in_(del_bot))
        .order_by(Movimiento.fecha_creacion.desc(), Movimiento.id)
        .limit(MOVIMIENTOS_CORREGIBLES)
    )
    return movimiento_id in ultimos.all()


def _corregir_registrado(
    sesion: Session, vinculo: VinculoTelegram, confirmado: BorradorTelegram
) -> Respuesta:
    """Abre una edición, todavía sin cambios, del `Movimiento` que salió de ese borrador."""
    if confirmado.movimiento_id is None:
        return YA_NO_EXISTE
    if not _es_corregible(sesion, vinculo.usuario_id, confirmado.movimiento_id):
        return MUY_ANTIGUO
    edicion = _nuevo(vinculo, es_edicion=True, movimiento_id=confirmado.movimiento_id)
    sesion.add(edicion)
    sesion.flush()
    return _presentar(sesion, edicion)


def _guardar(sesion: Session, borrador: BorradorTelegram) -> UUID:
    """Registra el `Movimiento` o le aplica los cambios, con las mismas reglas que la app."""
    usuario = Usuario(id=borrador.usuario_id, email=None)
    if borrador.es_edicion:
        assert borrador.movimiento_id is not None
        cambios = MovimientoEditado(**_cambios(borrador))
        return modificar_movimiento(
            sesion, usuario, borrador.movimiento_id, cambios, commit=False
        ).id
    datos = MovimientoNuevo.model_validate(borrador, from_attributes=True)
    return crear_movimiento(sesion, usuario, datos, commit=False).id


def _cambios(edicion: BorradorTelegram) -> dict:
    """Solo lo que se tocó: guardar no pisa lo que la app haya cambiado entretanto."""
    campos = ("tipo", "monto", "cuenta_id", "categoria_id", "fecha", "descripcion")
    return {c: valor for c in campos if (valor := getattr(edicion, c)) is not None}


def _confirmar(sesion: Session, borrador: BorradorTelegram) -> Respuesta:
    propuesta = _presentar(sesion, borrador)
    if borrador.estado != EstadoDeBorrador.PENDIENTE:
        return propuesta
    if borrador.es_edicion:
        assert borrador.movimiento_id is not None
        if not _cambios(borrador):
            return _presentar(sesion, borrador, "No cambiaste nada todavía.")
        if not _es_corregible(sesion, borrador.usuario_id, borrador.movimiento_id):
            borrador.estado = EstadoDeBorrador.CANCELADO
            return MUY_ANTIGUO
    try:
        # Savepoint: si la regla de negocio lo rechaza, el borrador sigue vivo.
        with sesion.begin_nested():
            movimiento_id = _guardar(sesion, borrador)
    except HTTPException as error:
        return _presentar(sesion, borrador, f"No se pudo guardar: {error.detail}.")
    borrador.estado = EstadoDeBorrador.CONFIRMADO
    borrador.movimiento_id = movimiento_id
    valores = _valores(sesion, borrador)
    assert valores is not None
    hecho = "Cambios guardados." if borrador.es_edicion else "Registrado."
    return Respuesta(
        f"{hecho}\n\n{_resumen(valores)}",
        [[_boton("Corregir", borrador, TipoDeAccion.CORREGIR)]],
    )


def _cancelar(borrador: BorradorTelegram) -> Respuesta:
    borrador.estado = EstadoDeBorrador.CANCELADO
    return EDICION_CANCELADA if borrador.es_edicion else CANCELADO


def _elegir(sesion: Session, borrador: BorradorTelegram, accion: Accion) -> Respuesta:
    """Pone la `Cuenta`, `Categoría` o tipo pulsado, si el bot se lo habría ofrecido."""
    valores = _valores(sesion, borrador)
    if valores is None:
        return _presentar(sesion, borrador)
    if accion.tipo is TipoDeAccion.ELEGIR_TIPO:
        if accion.valor not in list(TipoDeCategoria):
            return _presentar(sesion, borrador, OPCION_INVALIDA)
        if accion.valor != valores.tipo:
            borrador.tipo = TipoDeCategoria(accion.valor)
            # La que había es del otro tipo.
            borrador.categoria_id = None
        return _presentar(sesion, borrador)
    if accion.tipo is TipoDeAccion.ELEGIR_CUENTA:
        campo, registros = "cuenta_id", cuentas_de_dinero(sesion, borrador.usuario_id)
    else:
        campo = "categoria_id"
        registros = categorias_del_usuario(sesion, borrador.usuario_id, valores.tipo)
    elegido = accion.valor_como_id()
    if elegido not in {r.id for r in registros}:
        return _presentar(sesion, borrador, OPCION_INVALIDA)
    setattr(borrador, campo, elegido)
    return _presentar(sesion, borrador)


def _editar_campo(sesion: Session, borrador: BorradorTelegram, valor: str) -> Respuesta:
    """Ofrece las opciones del campo o, si es abierto, queda a la espera de que lo escriba."""
    actual = _presentar(sesion, borrador)
    valores = _valores(sesion, borrador)
    if valores is None or borrador.estado != EstadoDeBorrador.PENDIENTE:
        return actual
    if valor not in list(Campo):
        return _presentar(sesion, borrador, OPCION_INVALIDA)
    campo = Campo(valor)
    volver = _boton("Cancelar edición", borrador, TipoDeAccion.CANCELAR_EDICION)
    if campo is Campo.CUENTA:
        return _elegir_cuenta(sesion, borrador, "", volver)
    if campo is Campo.CATEGORIA:
        return _elegir_categoria(sesion, borrador, valores.tipo, "", volver)
    if campo is Campo.TIPO:
        tipos = [
            _boton(t.capitalize(), borrador, TipoDeAccion.ELEGIR_TIPO, t) for t in TipoDeCategoria
        ]
        return Respuesta("Elige el tipo:", [tipos, [volver]])
    # Uno solo por chat: el texto que llegue no puede ser ambiguo.
    sesion.execute(
        update(BorradorTelegram)
        .where(
            BorradorTelegram.chat_id == borrador.chat_id,
            BorradorTelegram.estado == EstadoDeBorrador.EDITANDO,
        )
        .values(estado=EstadoDeBorrador.PENDIENTE, campo_en_edicion=None)
    )
    borrador.estado = EstadoDeBorrador.EDITANDO
    borrador.campo_en_edicion = campo
    return Respuesta(COMO_ESCRIBIR[campo], [[volver]])


def escribir_valor(sesion: Session, vinculo: VinculoTelegram, texto: str) -> Respuesta | None:
    """Si el chat está corrigiendo un campo, le pone este texto. `None` si no espera nada."""
    bloquear_chat(sesion, vinculo.chat_id)
    borrador = sesion.scalar(
        select(BorradorTelegram)
        .where(
            BorradorTelegram.chat_id == vinculo.chat_id,
            BorradorTelegram.usuario_id == vinculo.usuario_id,
            BorradorTelegram.estado == EstadoDeBorrador.EDITANDO,
            BorradorTelegram.expira_en > datetime.now(UTC),
        )
        .with_for_update()
    )
    if borrador is None or borrador.campo_en_edicion is None:
        return None
    campo = Campo(borrador.campo_en_edicion)
    try:
        if campo is Campo.MONTO:
            borrador.monto = parsear_monto_cop(texto)
        elif campo is Campo.FECHA:
            borrador.fecha = parsear_fecha(texto)
        else:
            borrador.descripcion = parsear_descripcion(texto)
    except ValueError as error:
        volver = _boton("Cancelar edición", borrador, TipoDeAccion.CANCELAR_EDICION)
        return Respuesta(str(error), [[volver]])
    return _presentar(sesion, borrador)


def _responder_cerrado(borrador: BorradorTelegram) -> Respuesta | None:
    if borrador.estado is EstadoDeBorrador.CONFIRMADO:
        if borrador.es_edicion:
            return Respuesta("Esos cambios ya se guardaron.")
        return Respuesta("Ese movimiento ya se registró.")
    if borrador.estado is EstadoDeBorrador.CANCELADO:
        return Respuesta("Eso ya se canceló.")
    if borrador.estado is EstadoDeBorrador.EXPIRADO:
        return VENCIDO
    if borrador.expira_en <= datetime.now(UTC):
        borrador.estado = EstadoDeBorrador.EXPIRADO
        return VENCIDO
    return None


def pulsar(sesion: Session, vinculo: VinculoTelegram, datos: str | None) -> Respuesta:
    """Aplica el botón pulsado sobre un borrador de este chat y de su usuario."""
    accion = Accion.leer(datos)
    if accion is None:
        return BOTON_INVALIDO
    # El chat primero, como `escribir_valor`: dos updates suyos nunca se cruzan.
    bloquear_chat(sesion, vinculo.chat_id)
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
    if accion.tipo is TipoDeAccion.CORREGIR and borrador.estado is EstadoDeBorrador.CONFIRMADO:
        return _corregir_registrado(sesion, vinculo, borrador)
    if cerrado := _responder_cerrado(borrador):
        return cerrado
    match accion.tipo:
        case TipoDeAccion.CONFIRMAR:
            return _confirmar(sesion, borrador)
        case TipoDeAccion.CANCELAR:
            return _cancelar(borrador)
        case TipoDeAccion.CORREGIR:
            return _presentar(sesion, borrador, corregir=True)
        case TipoDeAccion.EDITAR_CAMPO:
            return _editar_campo(sesion, borrador, accion.valor)
        case TipoDeAccion.CANCELAR_EDICION:
            return _presentar(sesion, borrador)
        case _:
            return _elegir(sesion, borrador, accion)
