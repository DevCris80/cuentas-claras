"""Qué responde el bot a cada mensaje. No envía nada ni hace `commit`: eso es del webhook."""

from datetime import timedelta

from sqlalchemy.orm import Session

from cuentas_claras_api.config import Settings
from cuentas_claras_api.telegram.limites import alcanza_el_tope, bloquear_chat, registrar_uso
from cuentas_claras_api.telegram.tablas import TipoDeEventoLimite
from cuentas_claras_api.telegram.vinculos import (
    ResultadoDeCanje,
    canjear_codigo,
    desvincular,
    vinculo_del_chat,
)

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


def responder(sesion: Session, ajustes: Settings, chat_id: int, texto: str | None) -> str:
    """Aplica el mensaje de un chat privado y devuelve la respuesta en español."""
    if texto is not None and len(texto) > LARGO_MAXIMO:
        return MENSAJE_LARGO
    comando, argumento = _separar_comando((texto or "").strip())
    if comando == "/vincular":
        return _vincular(sesion, ajustes, chat_id, argumento)
    vinculo = vinculo_del_chat(sesion, chat_id)
    if vinculo is None:
        return COMO_VINCULAR
    if comando == "/desvincular":
        desvincular(sesion, vinculo)
        return DESVINCULADO
    if comando:
        return COMANDO_DESCONOCIDO
    if not argumento:
        return SOLO_TEXTO
    return IA_DESACTIVADA
