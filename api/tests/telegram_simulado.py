"""Dobles de Telegram y del LLM: ningún test sale a la red."""

from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field
from itertools import count

from fastapi.testclient import TestClient
from pydantic import SecretStr

from cuentas_claras_api.config import Settings, get_settings
from cuentas_claras_api.main import app
from cuentas_claras_api.telegram.cliente import Boton
from cuentas_claras_api.telegram.extraccion import ContextoExtraccion, SalidaCrudaExtractor

SECRETO = "secreto-de-prueba"
CABECERA = "X-Telegram-Bot-Api-Secret-Token"


def configurar(**cambios) -> None:
    """Ajustes del bot en este test; sin cambios, con secreto y con la IA apagada."""
    base = {"telegram_webhook_secret": SecretStr(SECRETO), "ia_habilitada": False}
    ajustes = Settings().model_copy(update=base | cambios)
    app.dependency_overrides[get_settings] = lambda: ajustes


@dataclass
class ExtractorSimulado:
    """Hace de LLM: devuelve `salida` o lanza `error`, y guarda lo que recibió."""

    salida: SalidaCrudaExtractor | None = None
    error: Exception | None = None
    contextos: list[ContextoExtraccion] = field(default_factory=list)

    def extraer(self, contexto: ContextoExtraccion) -> SalidaCrudaExtractor:
        self.contextos.append(contexto)
        if self.error is not None:
            raise self.error
        assert self.salida is not None
        return self.salida


@dataclass
class TelegramSimulado:
    """Hace de Telegram en los dos sentidos: manda updates y recibe lo que responde el bot."""

    http: TestClient
    enviados: list[tuple[int, str]] = field(default_factory=list)
    # Los botones del último mensaje enviado.
    botones: list[Boton] = field(default_factory=list)
    callbacks_respondidos: list[str] = field(default_factory=list)
    falla_al_enviar: bool = False
    _ids: Iterator[int] = field(default_factory=lambda: count(1))

    def enviar_mensaje(
        self, chat_id: int, texto: str, botones: Sequence[Sequence[Boton]] = ()
    ) -> None:
        if self.falla_al_enviar:
            raise RuntimeError("Telegram no responde")
        self.enviados.append((chat_id, texto))
        self.botones = [boton for fila in botones for boton in fila]
        # Límites de Telegram: `callback_data` de 1 a 64 bytes y 100 botones por mensaje.
        assert all(1 <= len(b.datos.encode()) <= 64 for b in self.botones)
        assert len(self.botones) <= 100

    def responder_callback(self, callback_id: str) -> None:
        self.callbacks_respondidos.append(callback_id)

    def update(self, texto: str | None, chat_id: int = 111, **cambios) -> dict:
        mensaje = {
            "message_id": 1,
            "chat": {"id": chat_id, "type": "private"},
            "from": {"id": chat_id, "is_bot": False, "first_name": "Ana"},
            "text": texto,
        }
        return {"update_id": next(self._ids), "message": mensaje | cambios}

    def pulsacion(self, datos: str | None, chat_id: int = 111, **cambios) -> dict:
        update_id = next(self._ids)
        callback = {
            "id": f"cb-{update_id}",
            "from": {"id": chat_id, "is_bot": False, "first_name": "Ana"},
            "message": {"message_id": 1, "chat": {"id": chat_id, "type": "private"}},
            "data": datos,
        }
        return {"update_id": update_id, "callback_query": callback | cambios}

    def recibe(self, update: dict, secreto: str | None = SECRETO):
        cabeceras = {} if secreto is None else {CABECERA: secreto}
        return self.http.post("/telegram/webhook", json=update, headers=cabeceras)

    def _respuesta_a(self, update: dict, chat_id: int) -> str:
        antes = len(self.enviados)
        assert self.recibe(update).status_code == 200
        [(destino, respuesta)] = self.enviados[antes:]
        assert destino == chat_id
        return respuesta

    def dice(self, texto: str | None, chat_id: int = 111) -> str:
        """El usuario escribe en su chat privado; devuelve la única respuesta del bot."""
        return self._respuesta_a(self.update(texto, chat_id), chat_id)

    def datos_de(self, texto: str) -> str:
        """El `callback_data` del botón con ese texto en el último mensaje."""
        [datos] = [b.datos for b in self.botones if b.texto == texto]
        return datos

    def pulsa_datos(self, datos: str | None, chat_id: int = 111) -> str:
        """El usuario pulsa un botón; siempre se cierra su indicador de carga."""
        update = self.pulsacion(datos, chat_id)
        respuesta = self._respuesta_a(update, chat_id)
        assert self.callbacks_respondidos[-1] == update["callback_query"]["id"]
        return respuesta

    def pulsa(self, texto: str) -> str:
        return self.pulsa_datos(self.datos_de(texto))
