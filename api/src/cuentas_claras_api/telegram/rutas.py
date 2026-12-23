import hmac
import logging
import secrets
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.dialects.postgresql import insert

from cuentas_claras_api.auth import UsuarioActual
from cuentas_claras_api.config import Settings, get_settings
from cuentas_claras_api.db import Sesion
from cuentas_claras_api.telegram.bot import atender_boton, atender_mensaje
from cuentas_claras_api.telegram.cliente import Telegram
from cuentas_claras_api.telegram.extraccion import Extractor
from cuentas_claras_api.telegram.peticiones import ActualizacionRecibida
from cuentas_claras_api.telegram.respuestas import CodigoVinculacionCreado
from cuentas_claras_api.telegram.tablas import (
    ActualizacionTelegram,
    CodigoVinculacionTelegram,
    hashear_codigo,
)
from cuentas_claras_api.telegram.vinculos import (
    desvincular,
    invalidar_codigos_pendientes,
    vinculo_del_usuario,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/telegram", tags=["telegram"])

VIGENCIA_DEL_CODIGO = timedelta(minutes=10)

Ajustes = Annotated[Settings, Depends(get_settings)]


@router.post("/codigo-vinculacion", status_code=status.HTTP_201_CREATED)
def crear_codigo_de_vinculacion(usuario: UsuarioActual, sesion: Sesion) -> CodigoVinculacionCreado:
    """Genera un código de un solo uso, válido 10 minutos, para `/vincular` en Telegram.

    El código solo se muestra en esta respuesta y reemplaza cualquier código pendiente anterior.
    Con un vínculo activo responde 409.
    """
    if vinculo_del_usuario(sesion, usuario.id) is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Ya tienes una cuenta de Telegram vinculada")
    invalidar_codigos_pendientes(sesion, usuario.id)
    codigo = secrets.token_urlsafe(12)
    expira_en = datetime.now(UTC) + VIGENCIA_DEL_CODIGO
    sesion.add(
        CodigoVinculacionTelegram(
            usuario_id=usuario.id, codigo_hash=hashear_codigo(codigo), expira_en=expira_en
        )
    )
    sesion.commit()
    return CodigoVinculacionCreado(codigo=codigo, expira_en=expira_en)


@router.delete("/vinculo", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_vinculo(usuario: UsuarioActual, sesion: Sesion) -> None:
    """Desvincula el chat de Telegram del usuario e invalida códigos pendientes."""
    vinculo = vinculo_del_usuario(sesion, usuario.id)
    if vinculo is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No tienes una cuenta de Telegram vinculada")
    desvincular(sesion, vinculo)
    sesion.commit()


def _verificar_secreto(
    ajustes: Ajustes,
    recibido: Annotated[str | None, Header(alias="X-Telegram-Bot-Api-Secret-Token")] = None,
) -> None:
    """401 si la petición no trae el secreto del webhook, o si no hay uno configurado."""
    secreto = ajustes.telegram_webhook_secret
    esperado = secreto.get_secret_value() if secreto is not None else ""
    # En bytes: `compare_digest` no acepta texto con caracteres que no sean ASCII.
    if not esperado or not hmac.compare_digest((recibido or "").encode(), esperado.encode()):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "El secreto del webhook no es válido")


def _intentar(envio: Callable[[], None]) -> None:
    """Envía a Telegram; si falla, lo ya guardado se conserva y solo queda en el log."""
    try:
        envio()
    except Exception as error:
        # Solo el tipo: el error de un cliente HTTP puede llevar el token del bot en la URL.
        logger.error("No se pudo responder en Telegram (%s)", type(error).__name__)


@router.post("/webhook", dependencies=[Depends(_verificar_secreto)])
def recibir_actualizacion(
    actualizacion: ActualizacionRecibida,
    sesion: Sesion,
    ajustes: Ajustes,
    telegram: Telegram,
    extractor: Extractor,
) -> None:
    """Recibe los mensajes y botones del bot. Solo la llama Telegram, con el secreto del webhook.

    Responde 200 aunque el mensaje se ignore o se rechace, para que Telegram no lo reenvíe.
    Cada `update_id` se procesa una sola vez.
    """
    chat_id = actualizacion.chat_privado()
    if chat_id is None:
        return
    # En la misma transacción que sus efectos: un repetido simultáneo espera aquí al primero,
    # y si este falla, el reenvío de Telegram sí se procesa.
    nueva = sesion.scalar(
        insert(ActualizacionTelegram)
        .values(update_id=actualizacion.update_id)
        .on_conflict_do_nothing()
        .returning(ActualizacionTelegram.update_id)
    )
    if nueva is None:
        return
    boton = actualizacion.callback_query
    if actualizacion.message is not None:
        texto = actualizacion.message.text
        respuesta = atender_mensaje(sesion, ajustes, extractor, chat_id, texto)
    else:
        respuesta = atender_boton(sesion, chat_id, boton.data if boton else None)
    sesion.commit()
    if boton is not None:
        _intentar(lambda: telegram.responder_callback(boton.id))
    _intentar(lambda: telegram.enviar_mensaje(chat_id, respuesta.texto, respuesta.botones))
