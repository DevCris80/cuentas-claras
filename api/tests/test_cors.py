from collections.abc import Callable, Iterator

import pytest
from fastapi.testclient import TestClient

from cuentas_claras_api.config import get_settings
from cuentas_claras_api.main import crear_app
from tests.conftest import UsuarioDePrueba

FRONTEND = "https://cuentas-claras.pages.dev"
LOCAL = "http://localhost:5173"
AJENO = "https://sitio-ajeno.example"


@pytest.fixture
def con_origenes(monkeypatch: pytest.MonkeyPatch) -> Iterator[Callable[[str | None], TestClient]]:
    """Arranca la API con `CORS_ORIGINS` (o sin definirla), como lo haría cada entorno."""
    clientes: list[TestClient] = []

    def arrancar(origenes: str | None) -> TestClient:
        if origenes is None:
            monkeypatch.delenv("CORS_ORIGINS", raising=False)
        else:
            monkeypatch.setenv("CORS_ORIGINS", origenes)
        get_settings.cache_clear()
        cliente = TestClient(crear_app())
        clientes.append(cliente)
        return cliente

    yield arrancar
    get_settings.cache_clear()
    for cliente in clientes:
        cliente.close()


def _preflight(cliente: TestClient, origen: str):
    return cliente.options(
        "/cuentas",
        headers={
            "Origin": origen,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization,content-type",
        },
    )


def test_un_preflight_desde_un_origen_permitido_recibe_permiso(con_origenes):
    cliente = con_origenes(FRONTEND)

    respuesta = _preflight(cliente, FRONTEND)

    assert respuesta.status_code == 200
    assert respuesta.headers["access-control-allow-origin"] == FRONTEND
    assert "POST" in respuesta.headers["access-control-allow-methods"]
    assert "authorization" in respuesta.headers["access-control-allow-headers"].lower()


def test_una_request_real_desde_un_origen_permitido_recibe_permiso(
    con_origenes, usuario: UsuarioDePrueba
):
    cliente = con_origenes(FRONTEND)

    respuesta = cliente.get(
        "/yo", headers={"Origin": FRONTEND, "Authorization": f"Bearer {usuario.token}"}
    )

    assert respuesta.status_code == 200
    assert respuesta.headers["access-control-allow-origin"] == FRONTEND


def test_un_preflight_desde_un_origen_no_permitido_no_recibe_permiso(con_origenes):
    cliente = con_origenes(FRONTEND)

    respuesta = _preflight(cliente, AJENO)

    assert "access-control-allow-origin" not in respuesta.headers


def test_una_request_real_desde_un_origen_no_permitido_no_recibe_permiso(
    con_origenes, usuario: UsuarioDePrueba
):
    cliente = con_origenes(FRONTEND)

    respuesta = cliente.get(
        "/yo", headers={"Origin": AJENO, "Authorization": f"Bearer {usuario.token}"}
    )

    assert "access-control-allow-origin" not in respuesta.headers


def test_se_pueden_definir_varios_origenes_separados_por_coma(con_origenes):
    cliente = con_origenes(f"{FRONTEND}, {LOCAL}")

    assert _preflight(cliente, FRONTEND).headers["access-control-allow-origin"] == FRONTEND
    assert _preflight(cliente, LOCAL).headers["access-control-allow-origin"] == LOCAL
    assert "access-control-allow-origin" not in _preflight(cliente, AJENO).headers


def test_no_se_habilitan_credenciales(con_origenes):
    cliente = con_origenes(FRONTEND)

    respuesta = _preflight(cliente, FRONTEND)

    assert "access-control-allow-credentials" not in respuesta.headers


def test_sin_la_variable_ningun_origen_recibe_permiso(con_origenes):
    """El desarrollo local va por el proxy de Vite (mismo origen) y no necesita CORS."""
    cliente = con_origenes(None)

    assert "access-control-allow-origin" not in _preflight(cliente, LOCAL).headers
    assert (
        "access-control-allow-origin"
        not in cliente.get("/salud", headers={"Origin": LOCAL}).headers
    )
    assert cliente.get("/salud", headers={"Origin": LOCAL}).status_code == 200
