"""Vinculación con Telegram: código de un solo uso y revocación del vínculo (HTTP + JWT real)."""

import hashlib
import logging
from datetime import UTC, datetime, timedelta
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import insert, select

from cuentas_claras_api.db import get_engine
from cuentas_claras_api.telegram.tablas import CodigoVinculacionTelegram, VinculoTelegram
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
