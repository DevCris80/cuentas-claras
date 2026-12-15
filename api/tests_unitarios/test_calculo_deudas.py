from datetime import date
from decimal import Decimal

import pytest

from cuentas_claras_api.deudas.calculo import (
    a_pagar,
    formatear_cop,
    mensaje_sobrepago_deuda,
    proximo_dia,
    ultimo_corte,
)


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


@pytest.mark.parametrize(
    ("monto", "esperado"),
    [
        ("200000", "$ 200.000"),
        ("200000.00", "$ 200.000"),
        ("200000.5", "$ 200.000,50"),
        ("200000.50", "$ 200.000,50"),
        ("200000.05", "$ 200.000,05"),
        ("500", "$ 500"),
        ("0.50", "$ 0,50"),
        ("1500000.00", "$ 1.500.000"),
    ],
)
def test_formatear_cop(monto: str, esperado: str):
    assert formatear_cop(Decimal(monto)) == esperado


CORTE = date(2026, 2, 1)
DESPUES = date(2026, 2, 10)
ANTES = date(2026, 1, 15)


@pytest.mark.parametrize(
    ("saldo_actual", "monto_nuevo", "fecha_nueva", "aporte_anterior", "esperado"),
    [
        ("-200000", "500000", DESPUES, "0", "Solo debes $ 200.000"),
        ("-200000.50", "200001", DESPUES, "0", "Solo debes $ 200.000,50"),
        ("-200000", "200000", DESPUES, "0", None),
        ("-200000", "100000", CORTE, "0", None),
        ("0", "1", DESPUES, "0", "Esta deuda ya está al día"),
        ("50000", "1", DESPUES, "0", "Esta deuda ya está al día"),
        ("0", "900000", ANTES, "0", None),
        ("50000", "900000", ANTES, "0", None),
        # Editar contando el aporte anterior.
        ("0", "200000", DESPUES, "200000", None),
        ("0", "250000", DESPUES, "200000", "Solo debes $ 200.000"),
        # Deuda ya sobrepagada (+50.000 tras borrar un gasto): no empeorarla pasa, subirla falla.
        ("50000", "200000", DESPUES, "200000", None),
        ("50000", "180000", DESPUES, "200000", None),
        ("50000", "210000", DESPUES, "200000", "Solo debes $ 150.000"),
        ("250000", "210000", DESPUES, "200000", "Esta deuda ya está al día"),
        # Pasar un gasto (-50.000) a ingreso cuando el saldo actual es -250.000 (base -200.000).
        ("-250000", "200000", DESPUES, "-50000", None),
        ("-250000", "250000", DESPUES, "-50000", "Solo debes $ 200.000"),
    ],
)
def test_mensaje_sobrepago_deuda(
    saldo_actual: str,
    monto_nuevo: str,
    fecha_nueva: date,
    aporte_anterior: str,
    esperado: str | None,
):
    assert (
        mensaje_sobrepago_deuda(
            saldo_actual=Decimal(saldo_actual),
            fecha_saldo_inicial=CORTE,
            monto_nuevo=Decimal(monto_nuevo),
            fecha_nueva=fecha_nueva,
            aporte_anterior=Decimal(aporte_anterior),
        )
        == esperado
    )
