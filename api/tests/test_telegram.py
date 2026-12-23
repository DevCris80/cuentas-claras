"""Bot de Telegram por HTTP: vínculo con JWT real y webhook con un cliente de Telegram simulado."""

import hashlib
import logging
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from itertools import count
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import func, insert, select, update

from cuentas_claras_api.config import Settings, get_settings
from cuentas_claras_api.db import get_engine
from cuentas_claras_api.main import app
from cuentas_claras_api.telegram.cliente import get_cliente_telegram
from cuentas_claras_api.telegram.tablas import (
    ActualizacionTelegram,
    CodigoVinculacionTelegram,
    EventoLimiteTelegram,
    VinculoTelegram,
)
from tests.conftest import UsuarioDePrueba

YA_VINCULADA = "Ya tienes una cuenta de Telegram vinculada"
SIN_VINCULO = "No tienes una cuenta de Telegram vinculada"


def _vincular(usuario: UsuarioDePrueba, chat_id: int) -> None:
    """Vincula directo en la base: el canje del código llega con el webhook."""
    with get_engine().begin() as conexion:
        conexion.execute(
            insert(VinculoTelegram).values(usuario_id=UUID(usuario.id), chat_id=chat_id)
        )


def _codigos() -> list[dict]:
    with get_engine().connect() as conexion:
        filas = conexion.execute(select(CodigoVinculacionTelegram.__table__))
        return [dict(fila) for fila in filas.mappings()]


def _chats_vinculados() -> dict[str, int]:
    with get_engine().connect() as conexion:
        filas = conexion.execute(select(VinculoTelegram.usuario_id, VinculoTelegram.chat_id))
        return {str(usuario_id): chat_id for usuario_id, chat_id in filas}


@pytest.mark.parametrize(
    ("metodo", "ruta"),
    [("POST", "/telegram/codigo-vinculacion"), ("DELETE", "/telegram/vinculo")],
)
def test_sin_jwt_se_rechaza_sin_efectos(
    anonimo: TestClient, usuario: UsuarioDePrueba, metodo: str, ruta: str
):
    _vincular(usuario, 111)

    respuesta = anonimo.request(metodo, ruta)

    assert respuesta.status_code == 401
    assert _codigos() == []
    assert _chats_vinculados() == {usuario.id: 111}


def test_el_codigo_se_entrega_una_vez_y_solo_se_guarda_su_hash(
    cliente: TestClient, usuario: UsuarioDePrueba, caplog: pytest.LogCaptureFixture
):
    caplog.set_level(logging.DEBUG)

    respuesta = cliente.post("/telegram/codigo-vinculacion")

    assert respuesta.status_code == 201
    cuerpo = respuesta.json()
    assert set(cuerpo) == {"codigo", "expira_en"}
    codigo = cuerpo["codigo"]
    # 12 bytes de entropía en base64 para URL.
    assert len(codigo) >= 16

    [guardado] = _codigos()
    assert guardado["codigo_hash"] == hashlib.sha256(codigo.encode()).hexdigest()
    assert str(guardado["usuario_id"]) == usuario.id
    assert guardado["usado_en"] is None
    assert all(codigo not in str(valor) for valor in guardado.values())
    assert codigo not in caplog.text


def test_el_codigo_expira_a_los_diez_minutos(cliente: TestClient):
    antes = datetime.now(UTC)

    respuesta = cliente.post("/telegram/codigo-vinculacion")

    despues = datetime.now(UTC)
    expira_en = datetime.fromisoformat(respuesta.json()["expira_en"])
    assert antes + timedelta(minutes=10) <= expira_en <= despues + timedelta(minutes=10)
    [guardado] = _codigos()
    assert guardado["expira_en"] == expira_en


def test_cada_codigo_es_distinto_e_invalida_el_anterior(cliente: TestClient):
    primero = cliente.post("/telegram/codigo-vinculacion").json()["codigo"]
    segundo = cliente.post("/telegram/codigo-vinculacion").json()["codigo"]

    assert primero != segundo
    por_hash = {c["codigo_hash"]: c for c in _codigos()}
    assert por_hash[hashlib.sha256(primero.encode()).hexdigest()]["usado_en"] is not None
    assert por_hash[hashlib.sha256(segundo.encode()).hexdigest()]["usado_en"] is None


def test_con_un_vinculo_activo_no_se_genera_codigo(cliente: TestClient, usuario: UsuarioDePrueba):
    _vincular(usuario, 111)

    respuesta = cliente.post("/telegram/codigo-vinculacion")

    assert respuesta.status_code == 409
    assert respuesta.json() == {"detail": YA_VINCULADA}
    assert _codigos() == []


def test_eliminar_el_vinculo_lo_revoca_invalida_codigos_y_permite_generar_otro(
    cliente: TestClient, usuario: UsuarioDePrueba
):
    codigo_previo = cliente.post("/telegram/codigo-vinculacion").json()["codigo"]
    _vincular(usuario, 111)

    respuesta = cliente.delete("/telegram/vinculo")

    assert respuesta.status_code == 204
    assert respuesta.content == b""
    assert _chats_vinculados() == {}
    [previo] = _codigos()
    assert previo["codigo_hash"] == hashlib.sha256(codigo_previo.encode()).hexdigest()
    assert previo["usado_en"] is not None
    assert cliente.post("/telegram/codigo-vinculacion").status_code == 201


def test_eliminar_sin_vinculo_responde_404(cliente: TestClient):
    respuesta = cliente.delete("/telegram/vinculo")

    assert respuesta.status_code == 404
    assert respuesta.json() == {"detail": SIN_VINCULO}


def test_otro_usuario_no_puede_revocar_ni_ve_afectado_su_estado_por_el_vinculo_ajeno(
    cliente: TestClient,
    cliente_de_otro: TestClient,
    usuario: UsuarioDePrueba,
    otro_usuario: UsuarioDePrueba,
):
    codigo = cliente.post("/telegram/codigo-vinculacion").json()["codigo"]
    _vincular(usuario, 111)

    revocacion = cliente_de_otro.delete("/telegram/vinculo")
    alta = cliente_de_otro.post("/telegram/codigo-vinculacion")

    assert revocacion.status_code == 404
    assert alta.status_code == 201
    assert _chats_vinculados() == {usuario.id: 111}
    por_usuario = {str(c["usuario_id"]): c["codigo_hash"] for c in _codigos()}
    assert por_usuario == {
        usuario.id: hashlib.sha256(codigo.encode()).hexdigest(),
        otro_usuario.id: hashlib.sha256(alta.json()["codigo"].encode()).hexdigest(),
    }


# --- Webhook ---

SECRETO = "secreto-de-prueba"
CABECERA = "X-Telegram-Bot-Api-Secret-Token"


@dataclass
class TelegramSimulado:
    """Hace de Telegram en los dos sentidos: manda updates y recibe lo que responde el bot."""

    http: TestClient
    enviados: list[tuple[int, str]] = field(default_factory=list)
    falla_al_enviar: bool = False
    _ids: Iterator[int] = field(default_factory=lambda: count(1))

    def enviar_mensaje(self, chat_id: int, texto: str) -> None:
        if self.falla_al_enviar:
            raise RuntimeError("Telegram no responde")
        self.enviados.append((chat_id, texto))

    def update(self, texto: str | None, chat_id: int = 111, **cambios) -> dict:
        mensaje = {
            "message_id": 1,
            "chat": {"id": chat_id, "type": "private"},
            "from": {"id": chat_id, "is_bot": False, "first_name": "Ana"},
            "text": texto,
        }
        return {"update_id": next(self._ids), "message": mensaje | cambios}

    def recibe(self, update: dict, secreto: str | None = SECRETO):
        cabeceras = {} if secreto is None else {CABECERA: secreto}
        return self.http.post("/telegram/webhook", json=update, headers=cabeceras)

    def dice(self, texto: str | None, chat_id: int = 111) -> str:
        """El usuario escribe en su chat privado; devuelve la única respuesta del bot."""
        antes = len(self.enviados)
        assert self.recibe(self.update(texto, chat_id)).status_code == 200
        [(destino, respuesta)] = self.enviados[antes:]
        assert destino == chat_id
        return respuesta


def _configurar(**cambios) -> None:
    ajustes = Settings(telegram_webhook_secret=SecretStr(SECRETO)).model_copy(update=cambios)
    app.dependency_overrides[get_settings] = lambda: ajustes


@pytest.fixture
def telegram(anonimo: TestClient) -> Iterator[TelegramSimulado]:
    simulado = TelegramSimulado(anonimo)
    app.dependency_overrides[get_cliente_telegram] = lambda: simulado
    _configurar()
    yield simulado
    app.dependency_overrides.clear()


def _nuevo_codigo(cliente: TestClient) -> str:
    return cliente.post("/telegram/codigo-vinculacion").json()["codigo"]


def _cuantos(tabla: type) -> int:
    with get_engine().connect() as conexion:
        return conexion.scalar(select(func.count()).select_from(tabla)) or 0


def _sin_efectos(telegram: TelegramSimulado) -> bool:
    return not telegram.enviados and _cuantos(ActualizacionTelegram) == 0


@pytest.mark.parametrize("secreto", [None, "", "otro", "secreto-de-pruebá"])
def test_el_webhook_rechaza_un_secreto_ausente_o_distinto(
    telegram: TelegramSimulado, cliente: TestClient, secreto: str | None
):
    update = telegram.update(f"/vincular {_nuevo_codigo(cliente)}")
    cabeceras = {} if secreto is None else {CABECERA.encode(): secreto.encode()}

    respuesta = telegram.http.post("/telegram/webhook", json=update, headers=cabeceras)

    assert respuesta.status_code == 401
    assert _sin_efectos(telegram)
    assert _chats_vinculados() == {}


@pytest.mark.parametrize("configurado", [None, SecretStr("")])
@pytest.mark.parametrize("secreto", [None, "", SECRETO])
def test_sin_secreto_configurado_el_webhook_rechaza_todo(
    telegram: TelegramSimulado, configurado: SecretStr | None, secreto: str | None
):
    _configurar(telegram_webhook_secret=configurado)

    assert telegram.recibe(telegram.update("hola"), secreto).status_code == 401
    assert _sin_efectos(telegram)


@pytest.mark.parametrize(
    "cambios",
    [
        {"chat": {"id": -5, "type": "group"}},
        {"chat": {"id": -5, "type": "supergroup"}},
        {"chat": {"id": -5, "type": "channel"}, "from": None},
        {"from": {"id": 222}},
        {"from": None},
    ],
)
def test_solo_se_atienden_chats_privados_del_propio_usuario(
    telegram: TelegramSimulado, cliente: TestClient, cambios: dict
):
    update = telegram.update(f"/vincular {_nuevo_codigo(cliente)}", **cambios)

    assert telegram.recibe(update).status_code == 200
    assert _sin_efectos(telegram)
    assert _chats_vinculados() == {}


def test_un_update_de_otro_tipo_se_ignora(telegram: TelegramSimulado):
    assert telegram.recibe({"update_id": 1, "edited_message": {"message_id": 1}}).status_code == 200
    assert _sin_efectos(telegram)


@pytest.mark.parametrize("texto", ["/start", "almuerzo 18 mil", "/desvincular", None])
def test_un_chat_sin_vincular_recibe_instrucciones(telegram: TelegramSimulado, texto: str | None):
    assert "/vincular" in telegram.dice(texto)
    assert _cuantos(EventoLimiteTelegram) == 0


def test_vincular_consume_el_codigo_y_enlaza_el_chat(
    telegram: TelegramSimulado,
    cliente: TestClient,
    usuario: UsuarioDePrueba,
    caplog: pytest.LogCaptureFixture,
):
    caplog.set_level(logging.DEBUG)
    codigo = _nuevo_codigo(cliente)

    respuesta = telegram.dice(f"/vincular {codigo}")

    assert "quedó vinculado" in respuesta
    assert _chats_vinculados() == {usuario.id: 111}
    assert _codigos()[0]["usado_en"] is not None
    assert codigo not in caplog.text


def test_vincular_acepta_el_comando_con_el_nombre_del_bot(
    telegram: TelegramSimulado, cliente: TestClient, usuario: UsuarioDePrueba
):
    telegram.dice(f"/vincular@cuentas_bot   {_nuevo_codigo(cliente)} ")

    assert _chats_vinculados() == {usuario.id: 111}


def test_un_codigo_usado_expirado_o_inexistente_no_vincula(
    telegram: TelegramSimulado,
    cliente: TestClient,
    cliente_de_otro: TestClient,
    usuario: UsuarioDePrueba,
):
    usado = _nuevo_codigo(cliente)
    telegram.dice(f"/vincular {usado}")
    expirado = _nuevo_codigo(cliente_de_otro)
    with get_engine().begin() as conexion:
        conexion.execute(
            update(CodigoVinculacionTelegram)
            .where(CodigoVinculacionTelegram.usado_en.is_(None))
            .values(expira_en=datetime.now(UTC) - timedelta(seconds=1))
        )

    respuestas = {telegram.dice(f"/vincular {c}", 222) for c in (usado, expirado, "inventado")}

    # El mismo texto en los tres casos: no revela si el código existió.
    [respuesta] = respuestas
    assert "no es válido o ya venció" in respuesta
    assert _chats_vinculados() == {usuario.id: 111}
    assert _cuantos(EventoLimiteTelegram) == 3


def test_vincular_sin_codigo_explica_como_y_no_cuenta_como_fallo(telegram: TelegramSimulado):
    assert "/vincular" in telegram.dice("/vincular")
    assert _cuantos(EventoLimiteTelegram) == 0


def test_un_chat_vinculado_no_se_vincula_a_otro_usuario_hasta_desvincular(
    telegram: TelegramSimulado,
    cliente: TestClient,
    cliente_de_otro: TestClient,
    usuario: UsuarioDePrueba,
    otro_usuario: UsuarioDePrueba,
):
    telegram.dice(f"/vincular {_nuevo_codigo(cliente)}")
    codigo = _nuevo_codigo(cliente_de_otro)

    assert "ya está vinculado" in telegram.dice(f"/vincular {codigo}")
    assert _chats_vinculados() == {usuario.id: 111}

    telegram.dice("/desvincular")
    telegram.dice(f"/vincular {codigo}")
    assert _chats_vinculados() == {otro_usuario.id: 111}


def test_un_usuario_vinculado_no_se_vincula_a_otro_chat(
    telegram: TelegramSimulado, cliente: TestClient, usuario: UsuarioDePrueba
):
    codigo = _nuevo_codigo(cliente)
    _vincular(usuario, 111)

    assert "ya está vinculada a otro chat" in telegram.dice(f"/vincular {codigo}", 222)
    assert _chats_vinculados() == {usuario.id: 111}


def test_desvincular_revoca_solo_el_propio_chat_e_invalida_codigos(
    telegram: TelegramSimulado,
    cliente: TestClient,
    usuario: UsuarioDePrueba,
    otro_usuario: UsuarioDePrueba,
):
    codigo = _nuevo_codigo(cliente)
    _vincular(usuario, 111)
    _vincular(otro_usuario, 222)

    assert "desvinculado" in telegram.dice("/desvincular")

    assert _chats_vinculados() == {otro_usuario.id: 222}
    assert "no es válido o ya venció" in telegram.dice(f"/vincular {codigo}")


def test_un_mensaje_de_mas_de_500_caracteres_se_rechaza(
    telegram: TelegramSimulado, usuario: UsuarioDePrueba
):
    _vincular(usuario, 111)

    assert "500 caracteres" in telegram.dice("a" * 501)
    assert "500 caracteres" not in telegram.dice("a" * 500)
    assert _cuantos(EventoLimiteTelegram) == 0


def test_un_update_repetido_se_procesa_una_sola_vez(telegram: TelegramSimulado):
    update = telegram.update("/vincular inventado")

    assert [telegram.recibe(update).status_code for _ in range(2)] == [200, 200]

    assert len(telegram.enviados) == 1
    assert _cuantos(EventoLimiteTelegram) == 1


def test_un_update_repetido_a_la_vez_se_procesa_una_sola_vez(telegram: TelegramSimulado):
    update = telegram.update("/vincular inventado")

    with ThreadPoolExecutor(8) as hilos:
        respuestas = list(hilos.map(telegram.recibe, [update] * 8))

    assert {r.status_code for r in respuestas} == {200}
    assert len(telegram.enviados) == 1
    assert _cuantos(EventoLimiteTelegram) == 1


def test_un_codigo_presentado_a_la_vez_desde_varios_chats_vincula_uno(
    telegram: TelegramSimulado, cliente: TestClient
):
    codigo = _nuevo_codigo(cliente)
    updates = [telegram.update(f"/vincular {codigo}", chat_id) for chat_id in range(1, 9)]

    with ThreadPoolExecutor(8) as hilos:
        respuestas = list(hilos.map(telegram.recibe, updates))

    assert {r.status_code for r in respuestas} == {200}
    assert len(_chats_vinculados()) == 1
    assert sum("quedó vinculado" in texto for _, texto in telegram.enviados) == 1


def test_tras_cinco_fallos_no_se_validan_mas_codigos_de_ese_chat(
    telegram: TelegramSimulado, cliente: TestClient, usuario: UsuarioDePrueba
):
    codigo = _nuevo_codigo(cliente)
    for _ in range(5):
        telegram.dice("/vincular inventado")

    assert "Demasiados intentos" in telegram.dice(f"/vincular {codigo}")
    assert _chats_vinculados() == {}
    assert _cuantos(EventoLimiteTelegram) == 5

    # El tope es por chat, y los fallos dejan de contar a los diez minutos.
    assert "no es válido" in telegram.dice("/vincular inventado", 222)
    with get_engine().begin() as conexion:
        conexion.execute(
            update(EventoLimiteTelegram).values(
                fecha_creacion=datetime.now(UTC) - timedelta(minutes=11)
            )
        )
    telegram.dice(f"/vincular {codigo}")
    assert _chats_vinculados() == {usuario.id: 111}


def test_el_tope_de_fallos_se_respeta_con_intentos_simultaneos(telegram: TelegramSimulado):
    _configurar(vincular_fallos_maximos=2)
    updates = [telegram.update("/vincular inventado") for _ in range(8)]

    with ThreadPoolExecutor(8) as hilos:
        list(hilos.map(telegram.recibe, updates))

    assert _cuantos(EventoLimiteTelegram) == 2
    assert sum("Demasiados intentos" in texto for _, texto in telegram.enviados) == 6


def test_si_telegram_falla_al_responder_el_efecto_queda_y_no_se_filtra_el_mensaje(
    telegram: TelegramSimulado,
    cliente: TestClient,
    usuario: UsuarioDePrueba,
    caplog: pytest.LogCaptureFixture,
):
    telegram.falla_al_enviar = True
    codigo = _nuevo_codigo(cliente)

    assert telegram.recibe(telegram.update(f"/vincular {codigo}")).status_code == 200

    assert _chats_vinculados() == {usuario.id: 111}
    assert "No se pudo responder" in caplog.text
    # Ni el error crudo (puede llevar el token en la URL) ni el código.
    assert "Telegram no responde" not in caplog.text
    assert codigo not in caplog.text
