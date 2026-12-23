"""Seam único: HTTP contra la API real, sobre el Postgres y el Auth del stack local de Supabase.

Requiere `supabase start`. Los tests usan su propia base de datos dentro del mismo
servidor Postgres, así que nunca tocan los datos de desarrollo.
"""

import os
import shutil
import subprocess
from collections.abc import Iterator
from dataclasses import dataclass
from functools import cache
from pathlib import Path

import httpx2 as httpx
import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, insert, text
from sqlalchemy.engine import make_url

RAIZ_API = Path(__file__).resolve().parent.parent
# Sobrescribible para correr varias suites a la vez sin que compartan tablas.
BD_DE_PRUEBA = os.environ.get("TEST_DATABASE", "cuentas_claras_test")

_url_dev = make_url(
    os.environ.get(
        "DATABASE_URL", "postgresql+psycopg://postgres:postgres@127.0.0.1:54322/postgres"
    )
)
# Debe quedar fijado antes de importar la app, que lee su configuración una sola vez.
os.environ["DATABASE_URL"] = _url_dev.set(database=BD_DE_PRUEBA).render_as_string(
    hide_password=False
)

from fastapi.testclient import TestClient  # noqa: E402

from cuentas_claras_api.categorias.tablas import CategoriasIniciales  # noqa: E402
from cuentas_claras_api.config import get_settings  # noqa: E402
from cuentas_claras_api.db import Base, get_engine  # noqa: E402
from cuentas_claras_api.main import app  # noqa: E402
from cuentas_claras_api.telegram.cliente import get_cliente_telegram  # noqa: E402
from cuentas_claras_api.telegram.extraccion import get_extractor  # noqa: E402
from tests.telegram_simulado import (  # noqa: E402
    ExtractorSimulado,
    TelegramSimulado,
    configurar,
)


@cache
def _estado_supabase() -> dict[str, str]:
    """Variables del stack local (`supabase status`), para no versionar ninguna clave."""
    # En Windows `npx` es un `.cmd`: hay que dar su ruta completa para poder ejecutarlo.
    npx = shutil.which("npx") or "npx"
    salida = subprocess.run(
        [npx, "supabase", "status", "-o", "env"],
        cwd=RAIZ_API.parent,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    pares = (linea.split("=", 1) for linea in salida.splitlines() if "=" in linea)
    return {clave: valor.strip('"') for clave, valor in pares}


def _clave(nombre: str) -> str:
    return os.environ.get(f"SUPABASE_{nombre}") or _estado_supabase()[nombre]


@dataclass(frozen=True)
class UsuarioDePrueba:
    id: str
    email: str
    token: str


def _usuario_de_prueba(email: str) -> UsuarioDePrueba:
    """Crea (si falta) un usuario real en Supabase Auth y devuelve un JWT real suyo."""
    auth = f"{get_settings().supabase_url}/auth/v1"
    password = "clave-de-prueba-123"
    servicio = _clave("SERVICE_ROLE_KEY")
    alta = httpx.post(
        f"{auth}/admin/users",
        headers={"apikey": servicio, "Authorization": f"Bearer {servicio}"},
        json={"email": email, "password": password, "email_confirm": True},
    )
    assert alta.status_code in (200, 422), alta.text  # 422: ya existía de una corrida anterior
    sesion = httpx.post(
        f"{auth}/token",
        params={"grant_type": "password"},
        headers={"apikey": _clave("ANON_KEY")},
        json={"email": email, "password": password},
    )
    sesion.raise_for_status()
    cuerpo = sesion.json()
    return UsuarioDePrueba(id=cuerpo["user"]["id"], email=email, token=cuerpo["access_token"])


@pytest.fixture(scope="session", autouse=True)
def _base_de_datos() -> None:
    """Crea la base de datos de prueba si falta y la lleva a la última migración."""
    admin = create_engine(_url_dev, isolation_level="AUTOCOMMIT")
    with admin.connect() as conexion:
        existe = conexion.scalar(
            text("SELECT 1 FROM pg_database WHERE datname = :nombre"), {"nombre": BD_DE_PRUEBA}
        )
        if not existe:
            conexion.execute(text(f'CREATE DATABASE "{BD_DE_PRUEBA}"'))
    admin.dispose()
    command.upgrade(Config(RAIZ_API / "alembic.ini"), "head")


@pytest.fixture(autouse=True)
def _tablas_limpias(_base_de_datos: None) -> Iterator[None]:
    yield
    tablas = ", ".join(f'"{t.schema}"."{t.name}"' for t in Base.metadata.sorted_tables)
    if tablas:
        with get_engine().begin() as conexion:
            conexion.execute(text(f"TRUNCATE {tablas} RESTART IDENTITY CASCADE"))


@pytest.fixture(scope="session")
def usuario() -> UsuarioDePrueba:
    return _usuario_de_prueba("prueba-a@cuentasclaras.test")


@pytest.fixture(scope="session")
def otro_usuario() -> UsuarioDePrueba:
    return _usuario_de_prueba("prueba-b@cuentasclaras.test")


@pytest.fixture(autouse=True)
def _sin_categorias_predefinidas(
    _tablas_limpias: None, usuario: UsuarioDePrueba, otro_usuario: UsuarioDePrueba
) -> None:
    """Los dos usuarios de siempre empiezan sin `Categoría`s: ya "recibieron" las suyas."""
    with get_engine().begin() as conexion:
        conexion.execute(
            insert(CategoriasIniciales), [{"usuario_id": u.id} for u in (usuario, otro_usuario)]
        )


def _cliente(token: str | None) -> TestClient:
    return TestClient(app, headers={"Authorization": f"Bearer {token}"} if token else None)


@pytest.fixture
def cliente(usuario: UsuarioDePrueba) -> Iterator[TestClient]:
    """Cliente HTTP autenticado como el usuario de prueba principal."""
    with _cliente(usuario.token) as c:
        yield c


@pytest.fixture
def cliente_de_otro(otro_usuario: UsuarioDePrueba) -> Iterator[TestClient]:
    """Cliente HTTP autenticado como un segundo usuario, para probar aislamiento."""
    with _cliente(otro_usuario.token) as c:
        yield c


@pytest.fixture
def anonimo() -> Iterator[TestClient]:
    with _cliente(None) as c:
        yield c


@pytest.fixture
def telegram(anonimo: TestClient) -> Iterator[TelegramSimulado]:
    """El webhook con un Telegram simulado y la IA apagada."""
    simulado = TelegramSimulado(anonimo)
    app.dependency_overrides[get_cliente_telegram] = lambda: simulado
    configurar()
    yield simulado
    app.dependency_overrides.clear()


@pytest.fixture
def extractor(telegram: TelegramSimulado) -> ExtractorSimulado:
    """Enciende la IA con un LLM simulado."""
    simulado = ExtractorSimulado()
    app.dependency_overrides[get_extractor] = lambda: simulado
    configurar(ia_habilitada=True)
    return simulado
