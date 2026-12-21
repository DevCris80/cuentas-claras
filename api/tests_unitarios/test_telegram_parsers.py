from datetime import date
from decimal import Decimal

import pytest

from cuentas_claras_api.telegram.parsers import (
    escapar_html_telegram,
    parsear_descripcion,
    parsear_fecha,
    parsear_monto_cop,
)


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        ("18000", Decimal("18000")),
        ("  18000  ", Decimal("18000")),
        ("18.000", Decimal("18000")),
        ("18,000", Decimal("18000")),
        ("1.250.000", Decimal("1250000")),
        ("1,250,000", Decimal("1250000")),
        ("$25.500", Decimal("25500")),
        ("$ 25.500", Decimal("25500")),
        ("COP 18000", Decimal("18000")),
        ("18.000 cop", Decimal("18000")),
        ("1500.50", Decimal("1500.50")),
        ("1500,50", Decimal("1500.50")),
        ("1500.5", Decimal("1500.50")),
        ("1.250.000,50", Decimal("1250000.50")),
        ("1,250,000.50", Decimal("1250000.50")),
        ("18 mil", Decimal("18000")),
        ("18MIL", Decimal("18000")),
        ("18k", Decimal("18000")),
        ("18K", Decimal("18000")),
        ("$18k", Decimal("18000")),
        ("18k cop", Decimal("18000")),
        ("1.5k", Decimal("1500")),
        ("1,5k", Decimal("1500")),
        ("1.25k", Decimal("1250")),
        ("1.500 mil", Decimal("1500000")),
        ("2 millones", Decimal("2000000")),
        ("1 millon", Decimal("1000000")),
        ("1 millón", Decimal("1000000")),
        ("1.5 millones", Decimal("1500000")),
        ("1,5 millones", Decimal("1500000")),
        ("2m", Decimal("2000000")),
        ("1.2m", Decimal("1200000")),
        ("1 palo", Decimal("1000000")),
        ("1.5 palos", Decimal("1500000")),
        ("una luca", Decimal("1000")),
        ("luca", Decimal("1000")),
        ("5 lucas", Decimal("5000")),
        ("5.5 lucas", Decimal("5500")),
        ("5 lukas", Decimal("5000")),
        ("media luca", Decimal("500")),
        ("medio palo", Decimal("500000")),
        ("un palo", Decimal("1000000")),
        ("un millón", Decimal("1000000")),
        ("un mil", Decimal("1000")),
        ("mil", Decimal("1000")),
        ("0.50", Decimal("0.50")),
        ("999999999999.99", Decimal("999999999999.99")),
    ],
)
def test_parsear_monto_cop_validos(texto: str, esperado: Decimal) -> None:
    resultado = parsear_monto_cop(texto)
    assert isinstance(resultado, Decimal)
    assert resultado == esperado


@pytest.mark.parametrize(
    "texto",
    [
        "",
        "   ",
        "0",
        "0.00",
        "-1000",
        "-18k",
        "hola",
        "almuerzo",
        "1500.555",
        "1000000000000",  # 13 dígitos enteros: supera Numeric(14, 2)
        "1.000.000.000.000",
        "1000000 millones",
        "18..000",
        "18,,000",
        "nan",
        "inf",
        "18k extra",
        "k",
        "m",
        "mm",
    ],
)
def test_parsear_monto_cop_invalidos(texto: str) -> None:
    with pytest.raises(ValueError):
        parsear_monto_cop(texto)


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        ("hoy", date(2026, 4, 15)),
        ("HOY", date(2026, 4, 15)),
        ("today", date(2026, 4, 15)),
        ("  Today ", date(2026, 4, 15)),
        ("ayer", date(2026, 4, 14)),
        ("yesterday", date(2026, 4, 14)),
        ("antier", date(2026, 4, 13)),
        ("anteayer", date(2026, 4, 13)),
        ("2026-03-01", date(2026, 3, 1)),
        ("01/03/2026", date(2026, 3, 1)),
        ("1/3/2026", date(2026, 3, 1)),
        ("01-03-2026", date(2026, 3, 1)),
        ("01/03", date(2026, 4, 15).replace(month=3, day=1)),
        ("1/3", date(2026, 3, 1)),
        ("15-04", date(2026, 4, 15)),
    ],
)
def test_parsear_fecha_validas(texto: str, esperado: date) -> None:
    assert parsear_fecha(texto, hoy=date(2026, 4, 15)) == esperado


@pytest.mark.parametrize(
    "texto",
    [
        "",
        "   ",
        "mañana",
        "tomorrow",
        "31/02/2026",
        "29/02/2026",
        "2026-13-01",
        "2026-04-31",
        "32/01",
        "2026/04/15",
        "no es una fecha",
    ],
)
def test_parsear_fecha_invalidas(texto: str) -> None:
    with pytest.raises(ValueError):
        parsear_fecha(texto, hoy=date(2026, 4, 15))


def test_parsear_fecha_cambio_de_anio() -> None:
    assert parsear_fecha("ayer", hoy=date(2026, 1, 1)) == date(2025, 12, 31)
    assert parsear_fecha("antier", hoy=date(2026, 1, 1)) == date(2025, 12, 30)


def test_parsear_descripcion_valida_y_limpiar() -> None:
    assert parsear_descripcion("  Almuerzo ejecutivo  ") == "Almuerzo ejecutivo"
    assert parsear_descripcion("") == ""
    assert parsear_descripcion("   ") == ""
    assert parsear_descripcion("-") == ""
    assert parsear_descripcion(" - ") == ""
    exacta = "a" * 200
    assert parsear_descripcion(exacta) == exacta


def test_parsear_descripcion_supera_maximo() -> None:
    with pytest.raises(ValueError, match="200"):
        parsear_descripcion("a" * 201)


def test_escapar_html_telegram() -> None:
    assert (
        escapar_html_telegram("<b>Café & pan</b> <script>alert(1)</script>")
        == "&lt;b&gt;Café &amp; pan&lt;/b&gt; &lt;script&gt;alert(1)&lt;/script&gt;"
    )
    assert escapar_html_telegram("Texto normal sin símbolos") == "Texto normal sin símbolos"
    assert escapar_html_telegram('Café "especial"') == 'Café "especial"'
