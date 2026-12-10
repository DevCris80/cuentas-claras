from datetime import date
from decimal import Decimal as D

import pytest

from cuentas_claras_api.bolsillos import calculo

INICIO = date(2026, 3, 10)


def test_el_cupo_es_arrastre_mas_recargas_y_el_disponible_resta_lo_consumido():
    ciclo = calculo.ciclo(
        INICIO, None, D("20000"), [D("100000"), D("30000")], [(date(2026, 3, 11), D("60000"))]
    )

    assert (ciclo.recargado, ciclo.cupo) == (D("130000"), D("150000"))
    assert (ciclo.consumido, ciclo.disponible) == (D("60000"), D("90000"))
    assert (ciclo.porcentaje, ciclo.estado) == (40, "bien")


def test_solo_consumen_los_gastos_cuya_fecha_cae_en_el_ciclo():
    gastos = [
        (date(2026, 3, 9), D("1")),
        (INICIO, D("20")),
        (date(2026, 3, 20), D("300")),
        (date(2026, 3, 21), D("4000")),
    ]

    cerrado = calculo.ciclo(INICIO, date(2026, 3, 20), D("0"), [D("10000")], gastos)
    abierto = calculo.ciclo(INICIO, None, D("0"), [D("10000")], gastos)

    assert cerrado.consumido == D("320")
    assert abierto.consumido == D("4320")


@pytest.mark.parametrize(
    ("gastado", "porcentaje", "estado"),
    [
        ("79999", 79, "bien"),
        ("80000", 80, "cerca"),
        ("99999", 99, "cerca"),
        ("100000", 100, "agotado"),
        ("130000", 130, "agotado"),
    ],
)
def test_estado_segun_lo_consumido(gastado: str, porcentaje: int, estado: str):
    ciclo = calculo.ciclo(INICIO, None, D("0"), [D("100000")], [(INICIO, D(gastado))])

    assert (ciclo.porcentaje, ciclo.estado) == (porcentaje, estado)


def test_un_faltante_deja_disponible_negativo_y_reduce_el_cupo_siguiente():
    corto = calculo.ciclo(INICIO, None, D("0"), [D("50000")], [(INICIO, D("65000"))])
    assert corto.disponible == D("-15000")

    siguiente = calculo.ciclo(INICIO, None, corto.disponible, [D("40000")], [])

    assert (siguiente.arrastre, siguiente.cupo) == (D("-15000"), D("25000"))


@pytest.mark.parametrize("arrastre", ["0", "-15000"])
def test_sin_cupo_esta_agotado(arrastre: str):
    ciclo = calculo.ciclo(INICIO, None, D(arrastre), [], [])

    assert (ciclo.porcentaje, ciclo.estado) == (100, "agotado")
