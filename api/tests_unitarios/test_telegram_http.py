"""Adaptadores HTTP de Telegram y de Gemini, con transporte simulado: nada sale a la red."""

import json
import logging
from collections.abc import Callable
from datetime import date

import httpx2 as httpx
import pytest
from pydantic import SecretStr, ValidationError

from cuentas_claras_api.config import Settings
from cuentas_claras_api.telegram.cliente import Boton, ClienteSinConfigurar
from cuentas_claras_api.telegram.cliente_http import ClienteTelegramHttp, ErrorDeTelegram
from cuentas_claras_api.telegram.dependencias import get_cliente_telegram, get_extractor
from cuentas_claras_api.telegram.extraccion import (
    SYSTEM_INSTRUCTION,
    ContextoExtraccion,
    CuentaParaLLM,
    ExtractorSinConfigurar,
    LimiteDelProveedor,
    ResultadoExtraccion,
    SalidaCrudaExtractor,
)
from cuentas_claras_api.telegram.gemini import (
    ESQUEMA_DE_SALIDA,
    ErrorDelProveedor,
    ExtractorGemini,
)

TOKEN = "123:token-secreto"
CLAVE = "clave-secreta"
CONTEXTO = ContextoExtraccion(
    mensaje="almuerzo 18 mil",
    hoy=date(2026, 1, 5),
    cuentas=[CuentaParaLLM(nombre="Efectivo", tipo="efectivo")],
    categorias_gasto=["Comida"],
    categorias_ingreso=[],
)
SALIDA = {
    "resultado": "propuesta",
    "motivo_rechazo": None,
    "tipo": "gasto",
    "monto": 18000,
    "cuenta": "Efectivo",
    "categoria": "Comida",
    "fecha": "2026-01-05",
    "descripcion": "Almuerzo",
}

type Manejador = Callable[[httpx.Request], httpx.Response]


def _http(manejador: Manejador) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(manejador))


def _telegram(manejador: Manejador) -> ClienteTelegramHttp:
    return ClienteTelegramHttp(SecretStr(TOKEN), _http(manejador))


def _gemini(manejador: Manejador) -> ExtractorGemini:
    return ExtractorGemini(SecretStr(CLAVE), "gemini-de-prueba", _http(manejador))


def _candidato(texto: str, motivo: str = "STOP") -> httpx.Response:
    contenido = {"role": "model", "parts": [{"text": texto}]}
    return httpx.Response(
        200, json={"candidates": [{"content": contenido, "finishReason": motivo}]}
    )


# --- Telegram ---


def test_enviar_mensaje_va_en_texto_plano_con_botones_y_timeout():
    peticiones: list[httpx.Request] = []

    def manejador(peticion: httpx.Request) -> httpx.Response:
        peticiones.append(peticion)
        return httpx.Response(200, json={"ok": True, "result": {}})

    texto = "Café <b> & pan"
    _telegram(manejador).enviar_mensaje(7, texto, [[Boton("Sí", "ok:x"), Boton("No", "no:x")]])

    [peticion] = peticiones
    assert str(peticion.url) == f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    # Sin `parse_mode`, `<` y `&` no se interpretan: no hay formato que inyectar.
    assert json.loads(peticion.content) == {
        "chat_id": 7,
        "text": texto,
        "link_preview_options": {"is_disabled": True},
        "reply_markup": {
            "inline_keyboard": [
                [
                    {"text": "Sí", "callback_data": "ok:x"},
                    {"text": "No", "callback_data": "no:x"},
                ]
            ]
        },
    }
    assert set(peticion.extensions["timeout"].values()) == {5}


def test_un_mensaje_sin_botones_no_lleva_teclado_y_el_callback_se_responde():
    cuerpos: dict[str, dict] = {}

    def manejador(peticion: httpx.Request) -> httpx.Response:
        cuerpos[peticion.url.path.rsplit("/", 1)[1]] = json.loads(peticion.content)
        return httpx.Response(200, json={"ok": True})

    cliente = _telegram(manejador)
    cliente.enviar_mensaje(7, "hola")
    cliente.responder_callback("cb-1")

    assert "reply_markup" not in cuerpos["sendMessage"]
    assert cuerpos["answerCallbackQuery"] == {"callback_query_id": "cb-1"}


def _sin_red(peticion: httpx.Request) -> httpx.Response:
    raise httpx.ConnectTimeout(f"no conecta a {peticion.url}", request=peticion)


@pytest.mark.parametrize(
    "manejador",
    [
        lambda _: httpx.Response(400, json={"ok": False, "description": "Bad Request"}),
        lambda _: httpx.Response(502, text="<html>"),
        _sin_red,
    ],
)
def test_un_error_de_telegram_no_lleva_el_token(
    manejador: Manejador, caplog: pytest.LogCaptureFixture
):
    caplog.set_level(logging.DEBUG)

    with pytest.raises(ErrorDeTelegram) as error:
        _telegram(manejador).enviar_mensaje(7, "hola")

    assert TOKEN not in str(error.value) + repr(error.value) + caplog.text
    # Tampoco encadenado: un traceback lo imprimiría.
    assert error.value.__cause__ is None and error.value.__suppress_context__


def test_un_envio_correcto_no_deja_el_token_en_el_log(caplog: pytest.LogCaptureFixture):
    caplog.set_level(logging.DEBUG)

    _telegram(lambda _: httpx.Response(200, json={"ok": True})).enviar_mensaje(7, "hola")

    assert TOKEN not in caplog.text


# --- Gemini ---


def test_la_peticion_a_gemini_separa_instrucciones_y_datos_y_acota_la_salida():
    peticiones: list[httpx.Request] = []

    def manejador(peticion: httpx.Request) -> httpx.Response:
        peticiones.append(peticion)
        return _candidato(json.dumps(SALIDA))

    salida = _gemini(manejador).extraer(CONTEXTO)

    assert salida == SalidaCrudaExtractor.model_validate(SALIDA)
    [peticion] = peticiones
    # La clave va solo en la cabecera, nunca en la URL.
    assert str(peticion.url) == (
        "https://generativelanguage.googleapis.com/v1beta/models/gemini-de-prueba:generateContent"
    )
    assert peticion.headers["x-goog-api-key"] == CLAVE
    assert max(peticion.extensions["timeout"].values()) <= 10
    cuerpo = json.loads(peticion.content)
    assert cuerpo["systemInstruction"] == {"parts": [{"text": SYSTEM_INSTRUCTION}]}
    [contenido] = cuerpo["contents"]
    assert contenido["role"] == "user"
    assert json.loads(contenido["parts"][0]["text"]) == CONTEXTO.model_dump(mode="json")
    assert "almuerzo" not in cuerpo["systemInstruction"]["parts"][0]["text"]
    configuracion = cuerpo["generationConfig"]
    assert configuracion["responseMimeType"] == "application/json"
    assert configuracion["responseJsonSchema"] == ESQUEMA_DE_SALIDA
    assert configuracion["maxOutputTokens"] <= 300
    assert configuracion["temperature"] <= 0.2
    assert configuracion["thinkingConfig"] == {"thinkingLevel": "MINIMAL"}


def test_el_esquema_enviado_corresponde_al_modelo_que_valida():
    campos = set(SalidaCrudaExtractor.model_fields)
    assert set(ESQUEMA_DE_SALIDA["properties"]) == campos
    assert set(ESQUEMA_DE_SALIDA["required"]) == campos
    assert ESQUEMA_DE_SALIDA["properties"]["resultado"]["enum"] == list(ResultadoExtraccion)


def test_el_limite_de_uso_de_gemini_se_distingue():
    with pytest.raises(LimiteDelProveedor):
        _gemini(lambda _: httpx.Response(429, json={"error": {}})).extraer(CONTEXTO)


@pytest.mark.parametrize(
    "manejador",
    [
        lambda _: httpx.Response(400, json={"error": {"message": f"key {CLAVE}"}}),
        lambda _: httpx.Response(503, text="caído"),
        lambda _: httpx.Response(200, text="no es json"),
        lambda _: httpx.Response(200, json={"promptFeedback": {"blockReason": "SAFETY"}}),
        lambda _: httpx.Response(200, json={"candidates": [{"finishReason": "SAFETY"}]}),
        lambda _: httpx.Response(200, json=[]),
        lambda _: _candidato('{"resultado": "prop', "MAX_TOKENS"),
        _sin_red,
    ],
)
def test_un_fallo_de_gemini_no_lleva_la_clave(
    manejador: Manejador, caplog: pytest.LogCaptureFixture
):
    caplog.set_level(logging.DEBUG)

    with pytest.raises(ErrorDelProveedor) as error:
        _gemini(manejador).extraer(CONTEXTO)

    assert CLAVE not in str(error.value) + caplog.text
    assert error.value.__cause__ is None and error.value.__suppress_context__


@pytest.mark.parametrize("texto", ["{}", '{"resultado": "propuesta", "id": 1}', "hola"])
def test_una_salida_que_no_cumple_el_esquema_se_rechaza(texto: str):
    with pytest.raises(ValidationError):
        _gemini(lambda _: _candidato(texto)).extraer(CONTEXTO)


# --- Selección según la configuración ---


def _ajustes(**cambios) -> Settings:
    base = {"telegram_bot_token": None, "gemini_api_key": None, "gemini_model": None}
    return Settings().model_copy(update=base | cambios)


def test_sin_credenciales_no_hay_clientes_reales():
    assert isinstance(get_cliente_telegram(_ajustes()), ClienteSinConfigurar)
    for ajustes in (
        _ajustes(),
        _ajustes(gemini_api_key=SecretStr(CLAVE)),
        _ajustes(gemini_model="x"),
        _ajustes(gemini_api_key=SecretStr(""), gemini_model="x"),
    ):
        assert isinstance(get_extractor(ajustes), ExtractorSinConfigurar)


def test_con_credenciales_se_usan_los_clientes_reales():
    ajustes = _ajustes(
        telegram_bot_token=SecretStr(TOKEN), gemini_api_key=SecretStr(CLAVE), gemini_model="x"
    )
    assert isinstance(get_cliente_telegram(ajustes), ClienteTelegramHttp)
    assert isinstance(get_extractor(ajustes), ExtractorGemini)
    assert TOKEN not in repr(ajustes) and CLAVE not in repr(ajustes)
