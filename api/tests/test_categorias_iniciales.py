from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from tests.conftest import _cliente, _usuario_de_prueba


@pytest.fixture
def recien_llegado() -> Iterator[TestClient]:
    """Un usuario que nunca ha listado sus categorías (a los demás se les marca como hecho)."""
    with _cliente(_usuario_de_prueba("prueba-nuevo@cuentasclaras.test").token) as c:
        yield c


def _nombres(cliente: TestClient, tipo: str) -> set[str]:
    respuesta = cliente.get("/categorias", params={"tipo": tipo})
    assert respuesta.status_code == 200, respuesta.text
    return {c["nombre"] for c in respuesta.json()}


def test_la_primera_vez_trae_las_predefinidas_y_las_borradas_no_vuelven(
    recien_llegado: TestClient,
):
    assert _nombres(recien_llegado, "gasto") == {
        "Comida",
        "Mercado",
        "Transporte",
        "Hogar",
        "Servicios",
        "Salud",
        "Educación",
        "Ocio",
        "Ropa",
    }
    assert _nombres(recien_llegado, "ingreso") == {
        "Salario",
        "Ingresos extra",
        "Ventas",
        "Inversiones",
    }

    for categoria in recien_llegado.get("/categorias").json():
        assert recien_llegado.delete(f"/categorias/{categoria['id']}").status_code == 204

    assert recien_llegado.get("/categorias").json() == []
