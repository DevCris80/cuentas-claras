import hmac
import logging
import secrets
from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.dialects.postgresql import insert

from cuentas_claras_api.auth import UsuarioActual
from cuentas_claras_api.config import Settings, get_settings
from cuentas_claras_api.db import Sesion
from cuentas_claras_api.telegram.bot import responder
from cuentas_claras_api.telegram.cliente import Telegram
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


@router.post("/webhook", dependencies=[Depends(_verificar_secreto)])
def recibir_actualizacion(
    actualizacion: ActualizacionRecibida, sesion: Sesion, ajustes: Ajustes, telegram: Telegram
) -> None:
    """Recibe los mensajes del bot. Solo la llama Telegram, con el secreto del webhook.

    Responde 200 aunque el mensaje se ignore o se rechace, para que Telegram no lo reenvíe.
    Cada `update_id` se procesa una sola vez.
    """
    mensaje = actualizacion.message
    if (
        mensaje is None
        or mensaje.chat.type != "private"
        or mensaje.remitente is None
        or mensaje.remitente.id != mensaje.chat.id
    ):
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
    respuesta = responder(sesion, ajustes, mensaje.chat.id, mensaje.text)
    sesion.commit()
    try:
        telegram.enviar_mensaje(mensaje.chat.id, respuesta)
    except Exception as error:
        # Solo el tipo: el error de un cliente HTTP puede llevar el token del bot en la URL.
        logger.error("No se pudo responder en Telegram (%s)", type(error).__name__)
