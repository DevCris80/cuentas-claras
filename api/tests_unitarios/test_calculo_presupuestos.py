from datetime import date
from decimal import Decimal

from cuentas_claras_api.presupuestos.calculo import comparar, meses
from cuentas_claras_api.presupuestos.respuestas import (
    Estado,
)

ENE, FEB, MAR, ABR = (date(2026, m, 1) for m in (1, 2, 3, 4))


def test_estado_segun_lo_gastado():
    limite = Decimal("100000")
    casos = [("79999.99", Estado.BIEN), ("80000", Estado.CERCA), ("99999.99", Estado.CERCA)]
    casos += [("100000", Estado.EXCEDIDO), ("150000", Estado.EXCEDIDO)]
    for gastado, estado in casos:
        assert comparar(ENE, limite, Decimal(gastado)).estado == estado, gastado


def test_el_porcentaje_redondea_hacia_abajo():
    assert comparar(ENE, Decimal("1000"), Decimal("999")).porcentaje == 99
    assert comparar(ENE, Decimal("1000"), Decimal("2500")).porcentaje == 250


def test_cada_mes_usa_el_ultimo_limite_que_ya_regia():
    limites = [(ENE, Decimal("100")), (MAR, Decimal("300"))]
    resultado = meses(limites, {}, ABR)
    assert [m.mes for m in resultado] == [ENE, FEB, MAR, ABR]
    assert [m.limite for m in resultado] == [100, 100, 300, 300]


def test_un_mes_sin_gastos_cuenta_cero():
    resultado = meses([(ENE, Decimal("100"))], {FEB: Decimal("90")}, FEB)
    assert [m.gastado for m in resultado] == [Decimal("0.00"), Decimal("90")]
    assert [m.estado for m in resultado] == [Estado.BIEN, Estado.CERCA]


def test_cruza_el_cambio_de_anio():
    resultado = meses([(date(2025, 11, 1), Decimal("100"))], {}, date(2026, 2, 1))
    assert [m.mes for m in resultado] == [
        date(2025, 11, 1),
        date(2025, 12, 1),
        date(2026, 1, 1),
        date(2026, 2, 1),
    ]


def test_antes_del_primer_limite_no_hay_meses():
    assert meses([(MAR, Decimal("100"))], {}, FEB) == []
