from datetime import date
from decimal import Decimal
from uuid import uuid4

import pytest

from cuentas_claras_api.telegram.acciones import Accion, TipoDeAccion
from cuentas_claras_api.telegram.textos import formatear_fecha, formatear_monto


@pytest.mark.parametrize("tipo", list(TipoDeAccion))
def test_una_accion_ida_y_vuelta_cabe_en_64_bytes(tipo: TipoDeAccion):
    for valor in ("", uuid4().hex):
        accion = Accion(tipo, uuid4(), valor)
        assert Accion.leer(accion.datos()) == accion
        assert len(accion.datos().encode()) <= 64


@pytest.mark.parametrize("datos", [None, "", "ok", "ok:x", "ok:ñ", ":", "zz:" + "A" * 22])
def test_datos_que_no_son_una_accion(datos: str | None):
    assert Accion.leer(datos) is None


@pytest.mark.parametrize(
    ("monto", "texto"),
    [
        ("18000", "$ 18.000"),
        ("18000.00", "$ 18.000"),
        ("1500000.5", "$ 1.500.000,50"),
        ("0.05", "$ 0,05"),
    ],
)
def test_formatear_monto(monto: str, texto: str):
    assert formatear_monto(Decimal(monto)) == texto


def test_formatear_fecha():
    assert formatear_fecha(date(2026, 1, 5)) == "05/01/2026"
