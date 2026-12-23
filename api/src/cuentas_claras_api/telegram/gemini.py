"""`ExtractorDeMovimiento` sobre Gemini: https://ai.google.dev/api/generate-content"""

from typing import Any

import httpx2 as httpx
from pydantic import SecretStr

from cuentas_claras_api.categorias.tablas import TipoDeCategoria
from cuentas_claras_api.telegram.extraccion import (
    SYSTEM_INSTRUCTION,
    ContextoExtraccion,
    LimiteDelProveedor,
    MotivoRechazo,
    ResultadoExtraccion,
    SalidaCrudaExtractor,
    construir_payload_usuario,
)

URL_BASE = "https://generativelanguage.googleapis.com/v1beta/models"
TIMEOUT_SEGUNDOS = 10
MAXIMO_DE_TOKENS = 300


def _o_nulo(tipo: str, **restricciones: Any) -> dict[str, Any]:
    return {"type": [tipo, "null"], **restricciones}


# `SalidaCrudaExtractor` en el subconjunto de JSON Schema que admite Gemini, sin `$ref`. Todo es
# obligatorio, aunque sea nulo, para que el modelo se pronuncie sobre cada campo.
ESQUEMA_DE_SALIDA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "resultado": {"type": "string", "enum": list(ResultadoExtraccion)},
        "motivo_rechazo": _o_nulo("string", enum=[*MotivoRechazo, None]),
        "tipo": _o_nulo("string", enum=[*TipoDeCategoria, None]),
        "monto": _o_nulo("number"),
        "cuenta": _o_nulo("string"),
        "categoria": _o_nulo("string"),
        "fecha": _o_nulo("string"),
        "descripcion": _o_nulo("string"),
    },
    "required": [
        "resultado",
        "motivo_rechazo",
        "tipo",
        "monto",
        "cuenta",
        "categoria",
        "fecha",
        "descripcion",
    ],
    "additionalProperties": False,
}


class ErrorDelProveedor(Exception):
    """La llamada falló o no devolvió texto. Nunca lleva la clave ni el cuerpo del error."""


class ExtractorGemini:
    def __init__(self, clave: SecretStr, modelo: str, http: httpx.Client) -> None:
        self._clave = clave
        self._modelo = modelo
        self._http = http

    def extraer(self, contexto: ContextoExtraccion) -> SalidaCrudaExtractor:
        return SalidaCrudaExtractor.model_validate_json(self._generar(contexto))

    def _generar(self, contexto: ContextoExtraccion) -> str:
        try:
            respuesta = self._http.post(
                f"{URL_BASE}/{self._modelo}:generateContent",
                headers={"x-goog-api-key": self._clave.get_secret_value()},
                json={
                    "systemInstruction": {"parts": [{"text": SYSTEM_INSTRUCTION}]},
                    "contents": [
                        {"role": "user", "parts": [{"text": construir_payload_usuario(contexto)}]}
                    ],
                    "generationConfig": {
                        "responseMimeType": "application/json",
                        "responseJsonSchema": ESQUEMA_DE_SALIDA,
                        "maxOutputTokens": MAXIMO_DE_TOKENS,
                        "temperature": 0,
                        # Lo que «piensa» el modelo gasta del máximo de tokens: con más nivel,
                        # la respuesta podría quedar cortada.
                        "thinkingConfig": {"thinkingLevel": "MINIMAL"},
                    },
                },
                timeout=TIMEOUT_SEGUNDOS,
            )
        except httpx.HTTPError as error:
            raise ErrorDelProveedor(type(error).__name__) from None
        if respuesta.status_code == 429:
            raise LimiteDelProveedor
        if not respuesta.is_success:
            raise ErrorDelProveedor(f"HTTP {respuesta.status_code}") from None
        try:
            candidato = respuesta.json()["candidates"][0]
            motivo = candidato.get("finishReason")
            if motivo == "STOP":
                return "".join(parte["text"] for parte in candidato["content"]["parts"])
        except ValueError, LookupError, TypeError, AttributeError:
            motivo = "respuesta sin contenido"
        # Cortada por el máximo de tokens, bloqueada por seguridad, etc.
        raise ErrorDelProveedor(f"Sin respuesta completa: {motivo}") from None
