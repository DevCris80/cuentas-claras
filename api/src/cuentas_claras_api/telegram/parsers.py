"""Parsers deterministas para edición de campos abiertos y escape seguro en Telegram."""

from __future__ import annotations

import html
import re
import unicodedata
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation

from pydantic import TypeAdapter, ValidationError

from cuentas_claras_api.comun.fechas import hoy_en_colombia
from cuentas_claras_api.comun.peticiones import Monto

_ADAPTADOR_MONTO: TypeAdapter[Decimal] = TypeAdapter(Monto)

_MAX_DESCRIPCION = 200

_MULTIPLICADORES: dict[str, Decimal] = {
    "k": Decimal("1000"),
    "mil": Decimal("1000"),
    "luca": Decimal("1000"),
    "lucas": Decimal("1000"),
    "luka": Decimal("1000"),
    "lukas": Decimal("1000"),
    "m": Decimal("1000000"),
    "mm": Decimal("1000000"),
    "millon": Decimal("1000000"),
    "millones": Decimal("1000000"),
    "palo": Decimal("1000000"),
    "palos": Decimal("1000000"),
}

_SUFIJOS_QUE_EXIGEN_CANTIDAD = frozenset({"k", "m", "mm"})

_NUMEROS_EN_PALABRA: dict[str, Decimal] = {
    "un": Decimal("1"),
    "una": Decimal("1"),
    "medio": Decimal("0.5"),
    "media": Decimal("0.5"),
}

_PATRON_MONTO = re.compile(
    r"^(?P<cantidad>\d+(?:[.,]\d+)*|un|una|medio|media)?\s*(?P<sufijo>[a-z]+)?$"
)
_PATRON_MILES = re.compile(r"^\d{1,3}(?:[.,]\d{3})+$")
_PATRON_ISO = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")
_PATRON_DMY = re.compile(r"^(\d{1,2})[/-](\d{1,2})[/-](\d{4})$")
_PATRON_DM = re.compile(r"^(\d{1,2})[/-](\d{1,2})$")

_FECHAS_RELATIVAS: dict[str, int] = {
    "hoy": 0,
    "today": 0,
    "ayer": -1,
    "yesterday": -1,
    "antier": -2,
    "anteayer": -2,
}


def normalizar_texto_clave(texto: str) -> str:
    """Convierte a minúsculas, compacta espacios y elimina tildes para comparar texto."""
    colapsado = " ".join(texto.strip().split()).lower()
    descompuesto = unicodedata.normalize("NFKD", colapsado)
    return "".join(c for c in descompuesto if not unicodedata.combining(c))


def escapar_html_telegram(texto: str) -> str:
    """Escapa `<`, `>` y `&` para usar `parse_mode="HTML"` en Telegram sin romper entidades."""
    return html.escape(texto, quote=False)


def _limpiar_moneda(texto: str) -> str:
    limpio = normalizar_texto_clave(texto)
    limpio = re.sub(r"^(?:\$|cop)\s*", "", limpio)
    limpio = re.sub(r"\s*(?:\$|cop)$", "", limpio)
    return limpio.strip()


def _formatear_monto(valor: Decimal) -> Decimal:
    if valor == valor.to_integral_value():
        return valor.quantize(Decimal("1"))
    return valor.quantize(Decimal("0.01"))


def _validar_monto_cop(valor: Decimal) -> Decimal:
    if not valor.is_finite() or valor <= 0:
        raise ValueError("El monto debe ser mayor a cero.")
    try:
        validado = _ADAPTADOR_MONTO.validate_python(valor)
    except ValidationError as exc:
        raise ValueError(
            "El monto debe ser positivo, tener hasta 2 decimales y máximo 14 dígitos."
        ) from exc
    return _formatear_monto(validado)


def _parsear_numero_texto(crudo: str, multiplicador: Decimal) -> Decimal:
    if not re.fullmatch(r"\d+(?:[.,]\d+)*", crudo):
        raise ValueError("No pude entender el monto. Usa solo números (por ejemplo: 18000 o 18k).")

    tiene_punto = "." in crudo
    tiene_coma = "," in crudo

    if tiene_punto and tiene_coma:
        ultimo_sep = "." if crudo.rfind(".") > crudo.rfind(",") else ","
        sep_miles = "," if ultimo_sep == "." else "."
        parte_entera, parte_frac = crudo.rsplit(ultimo_sep, 1)
        if not re.fullmatch(rf"\d{{1,3}}(?:{re.escape(sep_miles)}\d{{3}})+", parte_entera):
            raise ValueError("El formato de miles del monto no es válido.")
        if not (1 <= len(parte_frac) <= 2):
            raise ValueError("El monto no puede tener más de 2 decimales.")
        normalizado = f"{parte_entera.replace(sep_miles, '')}.{parte_frac}"
    elif tiene_punto or tiene_coma:
        sep = "." if tiene_punto else ","
        if crudo.count(sep) > 1:
            if not _PATRON_MILES.fullmatch(crudo):
                raise ValueError("El formato de miles del monto no es válido.")
            normalizado = crudo.replace(sep, "")
        else:
            parte_entera, parte_frac = crudo.split(sep)
            if len(parte_frac) in (1, 2):
                normalizado = f"{parte_entera}.{parte_frac}"
            elif len(parte_frac) == 3:
                if multiplicador == Decimal("1000000"):
                    normalizado = f"{parte_entera}.{parte_frac}"
                elif 1 <= len(parte_entera) <= 3 and parte_entera != "0":
                    normalizado = f"{parte_entera}{parte_frac}"
                else:
                    raise ValueError("El monto no puede tener más de 2 decimales.")
            else:
                raise ValueError("El monto no puede tener más de 2 decimales.")
    else:
        normalizado = crudo

    try:
        return Decimal(normalizado)
    except InvalidOperation as exc:
        raise ValueError(
            "No pude entender el monto. Escribe un valor en COP mayor a cero."
        ) from exc


def parsear_monto_cop(texto: str) -> Decimal:
    """Convierte texto en COP (`es-CO` o `en`) a un `Decimal` positivo válido."""
    limpio = _limpiar_moneda(texto)
    if not limpio:
        raise ValueError("Debes escribir un monto en COP mayor a cero.")

    if limpio.startswith("-"):
        raise ValueError("El monto debe ser mayor a cero.")

    coincidencia = _PATRON_MONTO.fullmatch(limpio)
    if coincidencia is None:
        raise ValueError("No pude entender el monto. Ejemplo válido: 18000, $25.500 o 18k.")

    cantidad_cruda = coincidencia.group("cantidad")
    sufijo = coincidencia.group("sufijo")

    if not cantidad_cruda and not sufijo:
        raise ValueError("Debes escribir un monto en COP mayor a cero.")

    multiplicador = Decimal("1")
    if sufijo is not None:
        if sufijo not in _MULTIPLICADORES:
            raise ValueError("No pude entender el monto. Ejemplo válido: 18000, 18 mil o 18k.")
        multiplicador = _MULTIPLICADORES[sufijo]

    if cantidad_cruda is None:
        if sufijo in _SUFIJOS_QUE_EXIGEN_CANTIDAD:
            raise ValueError(
                "No pude entender el monto. Escribe un número antes de k/m (ej.: 18k)."
            )
        cantidad = Decimal("1")
    elif cantidad_cruda in _NUMEROS_EN_PALABRA:
        if sufijo is None:
            raise ValueError("No pude entender el monto. Ejemplo válido: una luca o 18k.")
        cantidad = _NUMEROS_EN_PALABRA[cantidad_cruda]
    else:
        cantidad = _parsear_numero_texto(cantidad_cruda, multiplicador)

    return _validar_monto_cop(cantidad * multiplicador)


def parsear_fecha(texto: str, *, hoy: date | None = None) -> date:
    """Convierte texto de fecha relativo o explícito a `date` usando la zona de Colombia."""
    referencia = hoy if hoy is not None else hoy_en_colombia()
    limpio = normalizar_texto_clave(texto)
    if not limpio:
        raise ValueError("Debes escribir una fecha válida (por ejemplo: hoy, ayer o 15/04/2026).")

    if limpio in _FECHAS_RELATIVAS:
        return referencia + timedelta(days=_FECHAS_RELATIVAS[limpio])

    try:
        if coincidencia := _PATRON_ISO.fullmatch(limpio):
            anio, mes, dia = map(int, coincidencia.groups())
            return date(anio, mes, dia)
        if coincidencia := _PATRON_DMY.fullmatch(limpio):
            dia, mes, anio = map(int, coincidencia.groups())
            return date(anio, mes, dia)
        if coincidencia := _PATRON_DM.fullmatch(limpio):
            dia, mes = map(int, coincidencia.groups())
            return date(referencia.year, mes, dia)
    except ValueError as exc:
        raise ValueError(
            "Esa fecha no existe en el calendario. Usa AAAA-MM-DD o DD/MM/AAAA."
        ) from exc

    raise ValueError(
        "No pude entender la fecha. Usa «hoy», «ayer», «antier», AAAA-MM-DD, DD/MM/AAAA o DD/MM."
    )


def parsear_descripcion(texto: str) -> str:
    """Normaliza la descripción de un `Movimiento`; vacío o `-` la limpian."""
    limpia = texto.strip()
    if limpia == "-":
        return ""
    if len(limpia) > _MAX_DESCRIPCION:
        raise ValueError(f"La descripción no puede superar los {_MAX_DESCRIPCION} caracteres.")
    return limpia
