"""Qué responde el bot a cada mensaje o botón. Enviar la respuesta y el `commit` final son del
webhook."""

import logging
from datetime import timedelta

from sqlalchemy.orm import Session

from cuentas_claras_api.categorias.predefinidas import crear_si_es_la_primera_vez
from cuentas_claras_api.comun.fechas import hoy_en_colombia
from cuentas_claras_api.config import Settings
from cuentas_claras_api.telegram.borradores import SIN_CUENTAS, escribir_valor, proponer, pulsar
from cuentas_claras_api.telegram.catalogo import (
    categorias_del_usuario,
    cuentas_de_dinero,
    cuentas_del_usuario,
)
from cuentas_claras_api.telegram.cliente import Respuesta
from cuentas_claras_api.telegram.extraccion import (
    CategoriaCatalogo,
    CuentaCatalogo,
    ExtractorDeMovimiento,
    LimiteDelProveedor,
    RechazoNormalizado,
    construir_contexto_minimo,
    normalizar_y_validar_propuesta,
)
from cuentas_claras_api.telegram.limites import alcanza_el_tope, bloquear_chat, registrar_uso
from cuentas_claras_api.telegram.tablas import TipoDeEventoLimite, VinculoTelegram
from cuentas_claras_api.telegram.vinculos import (
    ResultadoDeCanje,
    canjear_codigo,
    desvincular,
    vinculo_del_chat,
)

logger = logging.getLogger(__name__)

LARGO_MAXIMO = 500

COMO_VINCULAR = (
    "Este chat no está vinculado a Cuentas Claras. Genera un código de vinculación "
    "y envíalo aquí así: /vincular CÓDIGO"
)
CHAT_YA_VINCULADO = "Este chat ya está vinculado. Para cambiar de cuenta, usa antes /desvincular"
MENSAJE_LARGO = f"El mensaje es muy largo: escríbelo en máximo {LARGO_MAXIMO} caracteres."
DEMASIADOS_INTENTOS = "Demasiados intentos fallidos. Espera unos minutos y vuelve a intentarlo."
DESVINCULADO = "Listo, este chat quedó desvinculado de Cuentas Claras."
SOLO_TEXTO = "Solo entiendo mensajes de texto."
COMANDO_DESCONOCIDO = "No conozco ese comando. Para desvincular este chat, usa /desvincular"
IA_DESACTIVADA = "El registro de movimientos por mensaje está desactivado por ahora."
TOPE_POR_MINUTO = "Vas muy rápido. Espera un minuto y vuelve a intentarlo."
TOPE_POR_DIA = "Llegaste al máximo de mensajes de hoy. Inténtalo mañana o regístralo en la app."
PROVEEDOR_SATURADO = "La IA está saturada en este momento. Inténtalo en unos minutos."
PROVEEDOR_CAIDO = "No pude procesar el mensaje. Inténtalo de nuevo o regístralo en la app."

RESPUESTA_AL_CANJE = {
    ResultadoDeCanje.VINCULADO: "Listo, este chat quedó vinculado a tu cuenta de Cuentas Claras.",
    ResultadoDeCanje.CODIGO_INVALIDO: "Ese código no es válido o ya venció. Genera uno nuevo.",
    ResultadoDeCanje.USUARIO_YA_VINCULADO: "Tu cuenta ya está vinculada a otro chat.",
}


def _separar_comando(texto: str) -> tuple[str, str]:
    """`/vincular@mi_bot abc` → `("/vincular", "abc")`; sin comando, `("", texto)`."""
    if not texto.startswith("/"):
        return "", texto
    comando, *resto = texto.split(maxsplit=1)
    return comando.split("@")[0].lower(), resto[0].strip() if resto else ""


def _vincular(sesion: Session, ajustes: Settings, chat_id: int, codigo: str) -> str:
    bloquear_chat(sesion, chat_id)
    if vinculo_del_chat(sesion, chat_id) is not None:
        return CHAT_YA_VINCULADO
    if not codigo:
        return COMO_VINCULAR
    if alcanza_el_tope(
        sesion,
        chat_id,
        TipoDeEventoLimite.VINCULAR_FALLIDO,
        maximo=ajustes.vincular_fallos_maximos,
        ventana=timedelta(minutes=ajustes.vincular_ventana_minutos),
    ):
        return DEMASIADOS_INTENTOS
    resultado = canjear_codigo(sesion, chat_id, codigo)
    if resultado is ResultadoDeCanje.CODIGO_INVALIDO:
        registrar_uso(sesion, chat_id, TipoDeEventoLimite.VINCULAR_FALLIDO)
    return RESPUESTA_AL_CANJE[resultado]


def _usos_del_llm_agotados(sesion: Session, ajustes: Settings, chat_id: int) -> str | None:
    """El aviso si el chat alcanzó un tope de llamadas al LLM; si no, cuenta esta."""
    bloquear_chat(sesion, chat_id)
    for maximo, ventana, aviso in (
        (ajustes.llm_maximo_por_dia, timedelta(days=1), TOPE_POR_DIA),
        (ajustes.llm_maximo_por_minuto, timedelta(minutes=1), TOPE_POR_MINUTO),
    ):
        if alcanza_el_tope(sesion, chat_id, TipoDeEventoLimite.LLM, maximo=maximo, ventana=ventana):
            return aviso
    registrar_uso(sesion, chat_id, TipoDeEventoLimite.LLM)
    return None


def _proponer_con_llm(
    sesion: Session,
    ajustes: Settings,
    extractor: ExtractorDeMovimiento,
    vinculo: VinculoTelegram,
    texto: str,
) -> Respuesta:
    """Extrae una propuesta del texto y la guarda como borrador."""
    if not ajustes.ia_habilitada:
        return Respuesta(IA_DESACTIVADA)
    chat_id, usuario_id = vinculo.chat_id, vinculo.usuario_id
    if not cuentas_de_dinero(sesion, usuario_id):
        return Respuesta(SIN_CUENTAS)
    if aviso := _usos_del_llm_agotados(sesion, ajustes, chat_id):
        return Respuesta(aviso)
    crear_si_es_la_primera_vez(sesion, usuario_id)
    cuentas = [
        CuentaCatalogo.model_validate(c, from_attributes=True)
        for c in cuentas_del_usuario(sesion, usuario_id)
    ]
    categorias = [
        CategoriaCatalogo.model_validate(c, from_attributes=True)
        for c in categorias_del_usuario(sesion, usuario_id)
    ]
    hoy = hoy_en_colombia()
    # Suelta la conexión y los bloqueos durante la llamada, que puede tardar segundos. El
    # `update_id` y el uso ya quedan guardados: un reenvío no llama al LLM otra vez.
    sesion.commit()
    try:
        salida = extractor.extraer(construir_contexto_minimo(texto, cuentas, categorias, hoy=hoy))
    except LimiteDelProveedor:
        return Respuesta(PROVEEDOR_SATURADO)
    except Exception as error:
        # Solo el tipo: el error del proveedor puede llevar la clave o el mensaje del usuario.
        logger.error("Falló la extracción con el LLM (%s)", type(error).__name__)
        return Respuesta(PROVEEDOR_CAIDO)
    resultado = normalizar_y_validar_propuesta(salida, cuentas, categorias, hoy=hoy)
    if isinstance(resultado, RechazoNormalizado):
        return Respuesta(resultado.mensaje_usuario)
    # El vínculo pudo cambiar durante la llamada.
    vigente = vinculo_del_chat(sesion, chat_id)
    if vigente is None or vigente.usuario_id != usuario_id:
        return Respuesta(COMO_VINCULAR)
    return proponer(sesion, vigente, resultado, texto)


def atender_mensaje(
    sesion: Session,
    ajustes: Settings,
    extractor: ExtractorDeMovimiento,
    chat_id: int,
    texto: str | None,
) -> Respuesta:
    """Aplica el mensaje de un chat privado y devuelve la respuesta en español."""
    if texto is not None and len(texto) > LARGO_MAXIMO:
        return Respuesta(MENSAJE_LARGO)
    comando, argumento = _separar_comando((texto or "").strip())
    if comando == "/vincular":
        return Respuesta(_vincular(sesion, ajustes, chat_id, argumento))
    vinculo = vinculo_del_chat(sesion, chat_id)
    if vinculo is None:
        return Respuesta(COMO_VINCULAR)
    if comando == "/desvincular":
        desvincular(sesion, vinculo)
        return Respuesta(DESVINCULADO)
    if comando:
        return Respuesta(COMANDO_DESCONOCIDO)
    if not argumento:
        return Respuesta(SOLO_TEXTO)
    if respuesta := escribir_valor(sesion, vinculo, argumento):
        return respuesta
    return _proponer_con_llm(sesion, ajustes, extractor, vinculo, argumento)


def atender_boton(sesion: Session, chat_id: int, datos: str | None) -> Respuesta:
    """Aplica el botón pulsado en un chat privado, sin llamar al LLM."""
    vinculo = vinculo_del_chat(sesion, chat_id)
    if vinculo is None:
        return Respuesta(COMO_VINCULAR)
    return pulsar(sesion, vinculo, datos)
