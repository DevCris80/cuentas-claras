from datetime import date
from decimal import Decimal

import pytest

from cuentas_claras_api.deudas.calculo import a_pagar, proximo_dia, ultimo_corte


@pytest.mark.parametrize(
    ("dia", "hoy", "esperado"),
    [
        (20, date(2026, 3, 25), date(2026, 3, 20)),
        (20, date(2026, 3, 20), date(2026, 3, 20)),  # el día del corte ya cuenta
        (20, date(2026, 3, 19), date(2026, 2, 20)),
        (20, date(2026, 1, 5), date(2025, 12, 20)),
        (31, date(2026, 2, 28), date(2026, 2, 28)),
        (31, date(2026, 3, 30), date(2026, 2, 28)),
        (31, date(2028, 3, 1), date(2028, 2, 29)),
        (31, date(2026, 4, 30), date(2026, 4, 30)),
    ],
)
def test_ultimo_corte(dia: int, hoy: date, esperado: date):
    assert ultimo_corte(dia, hoy) == esperado


@pytest.mark.parametrize(
    ("dia", "hoy", "esperado"),
    [
        (15, date(2026, 3, 12), date(2026, 3, 15)),
        (15, date(2026, 3, 15), date(2026, 3, 15)),
        (15, date(2026, 3, 16), date(2026, 4, 15)),
        (2, date(2026, 12, 31), date(2027, 1, 2)),
        (31, date(2026, 2, 26), date(2026, 2, 28)),
        (30, date(2026, 1, 31), date(2026, 2, 28)),
    ],
)
def test_proximo_dia(dia: int, hoy: date, esperado: date):
    assert proximo_dia(dia, hoy) == esperado


@pytest.mark.parametrize(
    ("saldo_al_corte", "pagado", "esperado"),
    [
        ("-500000", "0", "500000"),
        ("-500000", "200000", "300000"),
        ("-500000", "800000", "0"),  # pagó de más
        ("100000", "0", "0"),  # saldo a favor
    ],
)
def test_a_pagar(saldo_al_corte: str, pagado: str, esperado: str):
    assert a_pagar(Decimal(saldo_al_corte), Decimal(pagado)) == Decimal(esperado)
