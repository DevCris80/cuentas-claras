"""Qué hace cada botón, codificado en su `callback_data`.

Solo lleva identificadores, nunca datos como el monto: quien lo recibe los busca en la base
y comprueba que sean del chat. Telegram admite hasta 64 bytes.
"""

import base64
import binascii
from dataclasses import dataclass
from enum import StrEnum
from typing import Self
from uuid import UUID


class TipoDeAccion(StrEnum):
    CONFIRMAR = "ok"
    CANCELAR = "no"
    ELEGIR_CUENTA = "cu"
    ELEGIR_CATEGORIA = "ca"
    ELEGIR_TIPO = "ti"
    CORREGIR = "co"
    EDITAR_CAMPO = "ed"
    CANCELAR_EDICION = "ce"


class Campo(StrEnum):
    """Los campos que se pueden corregir."""

    MONTO = "monto"
    CUENTA = "cuenta"
    CATEGORIA = "categoria"
    TIPO = "tipo"
    FECHA = "fecha"
    DESCRIPCION = "descripcion"


@dataclass(frozen=True)
class Accion:
    tipo: TipoDeAccion
    borrador_id: UUID
    # Lo elegido: un `Campo`, un tipo, o el id en hexadecimal de una `Cuenta` o `Categoría`.
    valor: str = ""

    def datos(self) -> str:
        # El id en base64 (22 caracteres): con dos en hexadecimal no cabría en 64 bytes.
        borrador = base64.urlsafe_b64encode(self.borrador_id.bytes).decode().rstrip("=")
        return ":".join(filter(None, (self.tipo.value, borrador, self.valor)))

    @classmethod
    def leer(cls, datos: str | None) -> Self | None:
        """La acción de un botón, o `None` si el texto no es de uno de los nuestros."""
        partes = (datos or "").split(":", 2)
        if len(partes) < 2:
            return None
        try:
            accion = cls(
                TipoDeAccion(partes[0]),
                UUID(bytes=base64.urlsafe_b64decode(partes[1] + "==")),
                partes[2] if len(partes) == 3 else "",
            )
        except ValueError, binascii.Error:
            return None
        # El decodificador ignora caracteres extraños: solo vale lo que `datos` habría escrito.
        return accion if accion.datos() == datos else None

    def valor_como_id(self) -> UUID | None:
        try:
            return UUID(hex=self.valor)
        except ValueError:
            return None
