from datetime import date
from decimal import Decimal
from uuid import UUID

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from cuentas_claras_api.auth import Usuario
from cuentas_claras_api.bolsillos.tablas import Recarga
from cuentas_claras_api.categorias.tablas import TipoDeCategoria
from cuentas_claras_api.db import get_engine
from cuentas_claras_api.deudas.tablas import Deuda
from cuentas_claras_api.movimientos.peticiones import MovimientoEditado, MovimientoNuevo
from cuentas_claras_api.movimientos.servicios import crear_movimiento, modificar_movimiento
from tests.conftest import UsuarioDePrueba

LULO = {
    "nombre": "Lulo Bank",
    "tipo": "digital",
    "saldo_inicial": "1500000",
    "fecha_saldo_inicial": "2026-01-01",
}
INEXISTENTE = "00000000-0000-4000-8000-000000000000"


def _cuenta(cliente: TestClient, **cambios: str) -> dict:
    respuesta = cliente.post("/cuentas", json=LULO | cambios)
    assert respuesta.status_code == 201, respuesta.text
    return respuesta.json()


def _categoria(cliente: TestClient, nombre: str, tipo: str) -> dict:
    respuesta = cliente.post("/categorias", json={"nombre": nombre, "tipo": tipo})
    assert respuesta.status_code == 201, respuesta.text
    return respuesta.json()


def test_registrar_un_gasto_devuelve_el_movimiento_creado(cliente: TestClient):
    lulo = _cuenta(cliente)
    comida = _categoria(cliente, "Comida", "gasto")

    respuesta = cliente.post(
        "/movimientos",
        json={
            "cuenta_id": lulo["id"],
            "categoria_id": comida["id"],
            "tipo": "gasto",
            "monto": "20000",
            "fecha": "2026-02-01",
            "descripcion": "Almuerzo",
        },
    )

    assert respuesta.status_code == 201
    movimiento = respuesta.json()
    assert len(movimiento["id"]) == 36
    assert movimiento == {
        "id": movimiento["id"],
        "cuenta_id": lulo["id"],
        "categoria_id": comida["id"],
        "tipo": "gasto",
        "monto": "20000.00",
        "fecha": "2026-02-01",
        "descripcion": "Almuerzo",
        "bolsillo_id": None,
        "recarga_bolsillo_id": None,
    }


def _registrar(cliente: TestClient, cuenta: dict, categoria: dict, **cambios: str) -> dict:
    """Registra un Movimiento del tipo de su Categoría: 20000 el 2026-02-01, salvo `cambios`."""
    cuerpo = {
        "cuenta_id": cuenta["id"],
        "categoria_id": categoria["id"],
        "tipo": categoria["tipo"],
        "monto": "20000",
        "fecha": "2026-02-01",
    }
    respuesta = cliente.post("/movimientos", json=cuerpo | cambios)
    assert respuesta.status_code == 201, respuesta.text
    return respuesta.json()


def test_registrar_un_ingreso_sin_descripcion_lo_guarda_con_la_descripcion_vacia(
    cliente: TestClient,
):
    efectivo = _cuenta(cliente, nombre="Billetera", tipo="efectivo")
    aporte = _categoria(cliente, "Aporte de los padres", "ingreso")

    respuesta = cliente.post(
        "/movimientos",
        json={
            "cuenta_id": efectivo["id"],
            "categoria_id": aporte["id"],
            "tipo": "ingreso",
            "monto": "350000.50",
            "fecha": "2026-03-15",
        },
    )

    assert respuesta.status_code == 201
    movimiento = respuesta.json()
    assert movimiento == {
        "id": movimiento["id"],
        "cuenta_id": efectivo["id"],
        "categoria_id": aporte["id"],
        "tipo": "ingreso",
        "monto": "350000.50",
        "fecha": "2026-03-15",
        "descripcion": "",
        "bolsillo_id": None,
        "recarga_bolsillo_id": None,
    }


def test_la_descripcion_se_guarda_sin_espacios_alrededor(cliente: TestClient):
    movimiento = _registrar(
        cliente, _cuenta(cliente), _categoria(cliente, "Comida", "gasto"), descripcion="  Pan  "
    )

    assert movimiento["descripcion"] == "Pan"


def test_listar_devuelve_mis_movimientos_del_mas_reciente_al_mas_antiguo(cliente: TestClient):
    lulo = _cuenta(cliente)
    comida = _categoria(cliente, "Comida", "gasto")
    salario = _categoria(cliente, "Salario", "ingreso")
    febrero = _registrar(cliente, lulo, comida, fecha="2026-02-01", descripcion="Almuerzo")
    marzo = _registrar(cliente, lulo, salario, fecha="2026-03-01", monto="2000000")
    enero = _registrar(cliente, lulo, comida, fecha="2026-01-15", monto="8500.50")

    respuesta = cliente.get("/movimientos")

    assert respuesta.status_code == 200
    assert respuesta.json() == [
        {
            "id": marzo["id"],
            "cuenta_id": lulo["id"],
            "categoria_id": salario["id"],
            "tipo": "ingreso",
            "monto": "2000000.00",
            "fecha": "2026-03-01",
            "descripcion": "",
            "bolsillo_id": None,
            "recarga_bolsillo_id": None,
        },
        {
            "id": febrero["id"],
            "cuenta_id": lulo["id"],
            "categoria_id": comida["id"],
            "tipo": "gasto",
            "monto": "20000.00",
            "fecha": "2026-02-01",
            "descripcion": "Almuerzo",
            "bolsillo_id": None,
            "recarga_bolsillo_id": None,
        },
        {
            "id": enero["id"],
            "cuenta_id": lulo["id"],
            "categoria_id": comida["id"],
            "tipo": "gasto",
            "monto": "8500.50",
            "fecha": "2026-01-15",
            "descripcion": "",
            "bolsillo_id": None,
            "recarga_bolsillo_id": None,
        },
    ]


def test_entre_movimientos_de_la_misma_fecha_va_primero_el_ultimo_que_se_registro(
    cliente: TestClient,
):
    lulo = _cuenta(cliente)
    comida = _categoria(cliente, "Comida", "gasto")
    for descripcion in ["Desayuno", "Almuerzo", "Cena"]:
        _registrar(cliente, lulo, comida, descripcion=descripcion)

    respuesta = cliente.get("/movimientos")

    assert [m["descripcion"] for m in respuesta.json()] == ["Cena", "Almuerzo", "Desayuno"]


def test_sin_movimientos_la_lista_esta_vacia(cliente: TestClient):
    respuesta = cliente.get("/movimientos")

    assert respuesta.status_code == 200
    assert respuesta.json() == []


def test_leer_un_movimiento_lo_devuelve(cliente: TestClient):
    lulo = _cuenta(cliente)
    comida = _categoria(cliente, "Comida", "gasto")
    registrado = _registrar(cliente, lulo, comida, descripcion="Almuerzo")

    respuesta = cliente.get(f"/movimientos/{registrado['id']}")

    assert respuesta.status_code == 200
    assert respuesta.json() == {
        "id": registrado["id"],
        "cuenta_id": lulo["id"],
        "categoria_id": comida["id"],
        "tipo": "gasto",
        "monto": "20000.00",
        "fecha": "2026-02-01",
        "descripcion": "Almuerzo",
        "bolsillo_id": None,
        "recarga_bolsillo_id": None,
    }


def test_leer_un_movimiento_que_no_existe_responde_404(cliente: TestClient):
    respuesta = cliente.get(f"/movimientos/{INEXISTENTE}")

    assert respuesta.status_code == 404
    assert respuesta.json() == {"detail": "El movimiento no existe"}


# --- Validación al registrar ---


@pytest.mark.parametrize("monto", ["0", "0.00", "-20000", "-0.01"])
def test_registrar_un_movimiento_con_monto_cero_o_negativo_se_rechaza(
    cliente: TestClient, monto: str
):
    lulo = _cuenta(cliente)
    comida = _categoria(cliente, "Comida", "gasto")

    respuesta = cliente.post(
        "/movimientos",
        json={
            "cuenta_id": lulo["id"],
            "categoria_id": comida["id"],
            "tipo": "gasto",
            "monto": monto,
            "fecha": "2026-02-01",
        },
    )

    assert respuesta.status_code == 422
    assert cliente.get("/movimientos").json() == []


@pytest.mark.parametrize(
    "cambios",
    [
        pytest.param({"monto": "100.123"}, id="monto con tres decimales"),
        pytest.param({"monto": "1000000000000.00"}, id="monto de más de 14 dígitos"),
        pytest.param({"monto": "mucho"}, id="monto que no es un número"),
        pytest.param({"monto": None}, id="sin monto"),
        pytest.param({"fecha": "ayer"}, id="fecha que no es una fecha"),
        pytest.param({"fecha": None}, id="sin fecha"),
        pytest.param({"tipo": "transferencia"}, id="tipo que no existe"),
        pytest.param({"descripcion": "x" * 201}, id="descripción de más de 200 caracteres"),
    ],
)
def test_registrar_un_movimiento_con_datos_invalidos_se_rechaza(cliente: TestClient, cambios: dict):
    lulo = _cuenta(cliente)
    comida = _categoria(cliente, "Comida", "gasto")
    cuerpo = {
        "cuenta_id": lulo["id"],
        "categoria_id": comida["id"],
        "tipo": "gasto",
        "monto": "20000",
        "fecha": "2026-02-01",
    }

    respuesta = cliente.post("/movimientos", json=cuerpo | cambios)

    assert respuesta.status_code == 422
    assert cliente.get("/movimientos").json() == []


def test_una_descripcion_de_200_caracteres_se_acepta(cliente: TestClient):
    movimiento = _registrar(
        cliente, _cuenta(cliente), _categoria(cliente, "Comida", "gasto"), descripcion="x" * 200
    )

    assert movimiento["descripcion"] == "x" * 200


def test_registrar_un_gasto_con_una_categoria_de_ingreso_se_rechaza(cliente: TestClient):
    lulo = _cuenta(cliente)
    salario = _categoria(cliente, "Salario", "ingreso")

    respuesta = cliente.post(
        "/movimientos",
        json={
            "cuenta_id": lulo["id"],
            "categoria_id": salario["id"],
            "tipo": "gasto",
            "monto": "20000",
            "fecha": "2026-02-01",
        },
    )

    assert respuesta.status_code == 422
    assert respuesta.json() == {
        "detail": "La categoría «Salario» es de ingreso: no sirve para un movimiento de gasto"
    }
    assert cliente.get("/movimientos").json() == []


def test_registrar_un_ingreso_con_una_categoria_de_gasto_se_rechaza(cliente: TestClient):
    lulo = _cuenta(cliente)
    comida = _categoria(cliente, "Comida", "gasto")

    respuesta = cliente.post(
        "/movimientos",
        json={
            "cuenta_id": lulo["id"],
            "categoria_id": comida["id"],
            "tipo": "ingreso",
            "monto": "20000",
            "fecha": "2026-02-01",
        },
    )

    assert respuesta.status_code == 422
    assert respuesta.json() == {
        "detail": "La categoría «Comida» es de gasto: no sirve para un movimiento de ingreso"
    }
    assert cliente.get("/movimientos").json() == []


def test_registrar_un_movimiento_en_una_cuenta_que_no_existe_se_rechaza(cliente: TestClient):
    comida = _categoria(cliente, "Comida", "gasto")

    respuesta = cliente.post(
        "/movimientos",
        json={
            "cuenta_id": INEXISTENTE,
            "categoria_id": comida["id"],
            "tipo": "gasto",
            "monto": "20000",
            "fecha": "2026-02-01",
        },
    )

    assert respuesta.status_code == 422
    assert respuesta.json() == {"detail": "La cuenta del movimiento no existe"}
    assert cliente.get("/movimientos").json() == []


def test_registrar_un_movimiento_con_una_categoria_que_no_existe_se_rechaza(cliente: TestClient):
    lulo = _cuenta(cliente)

    respuesta = cliente.post(
        "/movimientos",
        json={
            "cuenta_id": lulo["id"],
            "categoria_id": INEXISTENTE,
            "tipo": "gasto",
            "monto": "20000",
            "fecha": "2026-02-01",
        },
    )

    assert respuesta.status_code == 422
    assert respuesta.json() == {"detail": "La categoría del movimiento no existe"}
    assert cliente.get("/movimientos").json() == []


# --- Editar ---


def test_editar_el_monto_de_un_movimiento_conserva_lo_demas(cliente: TestClient):
    lulo = _cuenta(cliente)
    comida = _categoria(cliente, "Comida", "gasto")
    registrado = _registrar(cliente, lulo, comida, descripcion="Almuerzo")

    respuesta = cliente.patch(f"/movimientos/{registrado['id']}", json={"monto": "25500.50"})

    assert respuesta.status_code == 200
    editado = {
        "id": registrado["id"],
        "cuenta_id": lulo["id"],
        "categoria_id": comida["id"],
        "tipo": "gasto",
        "monto": "25500.50",
        "fecha": "2026-02-01",
        "descripcion": "Almuerzo",
        "bolsillo_id": None,
        "recarga_bolsillo_id": None,
    }
    assert respuesta.json() == editado
    assert cliente.get(f"/movimientos/{registrado['id']}").json() == editado


def test_editar_la_fecha_de_un_movimiento_conserva_lo_demas(cliente: TestClient):
    lulo = _cuenta(cliente)
    comida = _categoria(cliente, "Comida", "gasto")
    registrado = _registrar(cliente, lulo, comida, descripcion="Almuerzo")

    respuesta = cliente.patch(f"/movimientos/{registrado['id']}", json={"fecha": "2026-01-31"})

    assert respuesta.status_code == 200
    assert respuesta.json() == {
        "id": registrado["id"],
        "cuenta_id": lulo["id"],
        "categoria_id": comida["id"],
        "tipo": "gasto",
        "monto": "20000.00",
        "fecha": "2026-01-31",
        "descripcion": "Almuerzo",
        "bolsillo_id": None,
        "recarga_bolsillo_id": None,
    }


def test_editar_la_descripcion_de_un_movimiento_conserva_lo_demas(cliente: TestClient):
    lulo = _cuenta(cliente)
    comida = _categoria(cliente, "Comida", "gasto")
    registrado = _registrar(cliente, lulo, comida, descripcion="Almuerzo")

    respuesta = cliente.patch(
        f"/movimientos/{registrado['id']}", json={"descripcion": "  Almuerzo con Ana  "}
    )

    assert respuesta.status_code == 200
    assert respuesta.json() == {
        "id": registrado["id"],
        "cuenta_id": lulo["id"],
        "categoria_id": comida["id"],
        "tipo": "gasto",
        "monto": "20000.00",
        "fecha": "2026-02-01",
        "descripcion": "Almuerzo con Ana",
        "bolsillo_id": None,
        "recarga_bolsillo_id": None,
    }


def test_editar_un_movimiento_permite_dejarlo_sin_descripcion(cliente: TestClient):
    registrado = _registrar(
        cliente, _cuenta(cliente), _categoria(cliente, "Comida", "gasto"), descripcion="Almuerzo"
    )

    respuesta = cliente.patch(f"/movimientos/{registrado['id']}", json={"descripcion": ""})

    assert respuesta.status_code == 200
    assert respuesta.json()["descripcion"] == ""


def test_editar_la_cuenta_de_un_movimiento_conserva_lo_demas(cliente: TestClient):
    lulo = _cuenta(cliente)
    efectivo = _cuenta(cliente, nombre="Billetera", tipo="efectivo")
    comida = _categoria(cliente, "Comida", "gasto")
    registrado = _registrar(cliente, lulo, comida, descripcion="Almuerzo")

    respuesta = cliente.patch(
        f"/movimientos/{registrado['id']}", json={"cuenta_id": efectivo["id"]}
    )

    assert respuesta.status_code == 200
    assert respuesta.json() == {
        "id": registrado["id"],
        "cuenta_id": efectivo["id"],
        "categoria_id": comida["id"],
        "tipo": "gasto",
        "monto": "20000.00",
        "fecha": "2026-02-01",
        "descripcion": "Almuerzo",
        "bolsillo_id": None,
        "recarga_bolsillo_id": None,
    }


def test_editar_la_categoria_de_un_movimiento_por_otra_del_mismo_tipo_conserva_lo_demas(
    cliente: TestClient,
):
    lulo = _cuenta(cliente)
    comida = _categoria(cliente, "Comida", "gasto")
    transporte = _categoria(cliente, "Transporte", "gasto")
    registrado = _registrar(cliente, lulo, comida, descripcion="Taxi")

    respuesta = cliente.patch(
        f"/movimientos/{registrado['id']}", json={"categoria_id": transporte["id"]}
    )

    assert respuesta.status_code == 200
    assert respuesta.json() == {
        "id": registrado["id"],
        "cuenta_id": lulo["id"],
        "categoria_id": transporte["id"],
        "tipo": "gasto",
        "monto": "20000.00",
        "fecha": "2026-02-01",
        "descripcion": "Taxi",
        "bolsillo_id": None,
        "recarga_bolsillo_id": None,
    }


def test_editar_el_tipo_de_un_movimiento_junto_con_una_categoria_de_ese_tipo_se_acepta(
    cliente: TestClient,
):
    lulo = _cuenta(cliente)
    comida = _categoria(cliente, "Comida", "gasto")
    salario = _categoria(cliente, "Salario", "ingreso")
    registrado = _registrar(cliente, lulo, comida)

    respuesta = cliente.patch(
        f"/movimientos/{registrado['id']}",
        json={"tipo": "ingreso", "categoria_id": salario["id"]},
    )

    assert respuesta.status_code == 200
    assert respuesta.json() == {
        "id": registrado["id"],
        "cuenta_id": lulo["id"],
        "categoria_id": salario["id"],
        "tipo": "ingreso",
        "monto": "20000.00",
        "fecha": "2026-02-01",
        "descripcion": "",
        "bolsillo_id": None,
        "recarga_bolsillo_id": None,
    }


def test_editar_solo_la_categoria_de_un_gasto_por_una_de_ingreso_se_rechaza(cliente: TestClient):
    lulo = _cuenta(cliente)
    comida = _categoria(cliente, "Comida", "gasto")
    salario = _categoria(cliente, "Salario", "ingreso")
    registrado = _registrar(cliente, lulo, comida)

    respuesta = cliente.patch(
        f"/movimientos/{registrado['id']}", json={"categoria_id": salario["id"]}
    )

    assert respuesta.status_code == 422
    assert respuesta.json() == {
        "detail": "La categoría «Salario» es de ingreso: no sirve para un movimiento de gasto"
    }
    assert cliente.get(f"/movimientos/{registrado['id']}").json() == registrado


def test_editar_solo_el_tipo_de_un_movimiento_sin_cambiar_su_categoria_se_rechaza(
    cliente: TestClient,
):
    registrado = _registrar(cliente, _cuenta(cliente), _categoria(cliente, "Comida", "gasto"))

    respuesta = cliente.patch(f"/movimientos/{registrado['id']}", json={"tipo": "ingreso"})

    assert respuesta.status_code == 422
    assert respuesta.json() == {
        "detail": "La categoría «Comida» es de gasto: no sirve para un movimiento de ingreso"
    }
    assert cliente.get(f"/movimientos/{registrado['id']}").json() == registrado


@pytest.mark.parametrize(
    ("cambios", "detalle"),
    [
        pytest.param({"cuenta_id": INEXISTENTE}, "La cuenta del movimiento no existe", id="cuenta"),
        pytest.param(
            {"categoria_id": INEXISTENTE}, "La categoría del movimiento no existe", id="categoría"
        ),
    ],
)
def test_editar_un_movimiento_hacia_una_cuenta_o_categoria_que_no_existe_se_rechaza(
    cliente: TestClient, cambios: dict, detalle: str
):
    registrado = _registrar(cliente, _cuenta(cliente), _categoria(cliente, "Comida", "gasto"))

    respuesta = cliente.patch(f"/movimientos/{registrado['id']}", json=cambios)

    assert respuesta.status_code == 422
    assert respuesta.json() == {"detail": detalle}
    assert cliente.get(f"/movimientos/{registrado['id']}").json() == registrado


@pytest.mark.parametrize(
    "cambios",
    [
        pytest.param({"monto": "0"}, id="monto cero"),
        pytest.param({"monto": "-20000"}, id="monto negativo"),
        pytest.param({"monto": "100.123"}, id="monto con tres decimales"),
        pytest.param({"fecha": "ayer"}, id="fecha que no es una fecha"),
        pytest.param({"tipo": "transferencia"}, id="tipo que no existe"),
        pytest.param({"descripcion": "x" * 201}, id="descripción de más de 200 caracteres"),
        pytest.param({"usuario_id": INEXISTENTE}, id="campo que no se puede editar"),
    ],
)
def test_editar_un_movimiento_con_datos_invalidos_se_rechaza(cliente: TestClient, cambios: dict):
    registrado = _registrar(cliente, _cuenta(cliente), _categoria(cliente, "Comida", "gasto"))

    respuesta = cliente.patch(f"/movimientos/{registrado['id']}", json=cambios)

    assert respuesta.status_code == 422
    assert cliente.get(f"/movimientos/{registrado['id']}").json() == registrado


def test_editar_un_movimiento_que_no_existe_responde_404(cliente: TestClient):
    respuesta = cliente.patch(f"/movimientos/{INEXISTENTE}", json={"monto": "1"})

    assert respuesta.status_code == 404
    assert respuesta.json() == {"detail": "El movimiento no existe"}


# --- Eliminar ---


def test_eliminar_un_movimiento_lo_quita_de_la_lista(cliente: TestClient):
    lulo = _cuenta(cliente)
    comida = _categoria(cliente, "Comida", "gasto")
    almuerzo = _registrar(cliente, lulo, comida, descripcion="Almuerzo")
    cena = _registrar(cliente, lulo, comida, descripcion="Cena")

    respuesta = cliente.delete(f"/movimientos/{almuerzo['id']}")

    assert respuesta.status_code == 204
    assert respuesta.content == b""
    assert cliente.get("/movimientos").json() == [cena]
    assert cliente.get(f"/movimientos/{almuerzo['id']}").status_code == 404


def test_eliminar_un_movimiento_que_no_existe_responde_404(cliente: TestClient):
    respuesta = cliente.delete(f"/movimientos/{INEXISTENTE}")

    assert respuesta.status_code == 404
    assert respuesta.json() == {"detail": "El movimiento no existe"}


# --- Saldo de la Cuenta (Saldo inicial de 1500000 con fecha de corte 2026-01-01) ---


def _saldo(cliente: TestClient, cuenta: dict) -> str:
    respuesta = cliente.get(f"/cuentas/{cuenta['id']}")
    assert respuesta.status_code == 200, respuesta.text
    return respuesta.json()["saldo"]


def test_un_gasto_posterior_a_la_fecha_de_corte_baja_el_saldo_de_la_cuenta(cliente: TestClient):
    lulo = _cuenta(cliente)
    comida = _categoria(cliente, "Comida", "gasto")

    _registrar(cliente, lulo, comida, monto="20000", fecha="2026-02-01")

    assert _saldo(cliente, lulo) == "1480000.00"


def test_un_gasto_anterior_a_la_fecha_de_corte_no_cambia_el_saldo_de_la_cuenta(
    cliente: TestClient,
):
    lulo = _cuenta(cliente)
    comida = _categoria(cliente, "Comida", "gasto")
    _registrar(cliente, lulo, comida, monto="20000", fecha="2026-02-01")

    _registrar(cliente, lulo, comida, monto="50000", fecha="2025-12-31")

    assert _saldo(cliente, lulo) == "1480000.00"


def test_un_gasto_del_mismo_dia_de_la_fecha_de_corte_baja_el_saldo(cliente: TestClient):
    lulo = _cuenta(cliente)
    comida = _categoria(cliente, "Comida", "gasto")

    _registrar(cliente, lulo, comida, monto="20000", fecha="2026-01-01")

    assert _saldo(cliente, lulo) == "1480000.00"


def test_un_ingreso_posterior_a_la_fecha_de_corte_sube_el_saldo_de_la_cuenta(cliente: TestClient):
    lulo = _cuenta(cliente)
    aporte = _categoria(cliente, "Aporte de los padres", "ingreso")

    _registrar(cliente, lulo, aporte, monto="350000.50", fecha="2026-01-15")

    assert _saldo(cliente, lulo) == "1850000.50"


def test_un_ingreso_anterior_a_la_fecha_de_corte_no_cambia_el_saldo_de_la_cuenta(
    cliente: TestClient,
):
    lulo = _cuenta(cliente)
    salario = _categoria(cliente, "Salario", "ingreso")

    _registrar(cliente, lulo, salario, monto="2000000", fecha="2025-12-15")

    assert _saldo(cliente, lulo) == "1500000.00"


def test_el_saldo_es_el_saldo_inicial_mas_los_ingresos_menos_los_gastos(cliente: TestClient):
    lulo = _cuenta(cliente)
    comida = _categoria(cliente, "Comida", "gasto")
    transporte = _categoria(cliente, "Transporte", "gasto")
    salario = _categoria(cliente, "Salario", "ingreso")
    _registrar(cliente, lulo, salario, monto="2000000", fecha="2026-01-30")
    _registrar(cliente, lulo, comida, monto="20000", fecha="2026-02-01")
    _registrar(cliente, lulo, transporte, monto="3200.50", fecha="2026-02-02")

    respuesta = cliente.get("/cuentas")

    assert [c["saldo"] for c in respuesta.json()] == ["3476799.50"]


def test_los_gastos_pueden_dejar_el_saldo_de_la_cuenta_en_negativo(cliente: TestClient):
    efectivo = _cuenta(cliente, nombre="Billetera", tipo="efectivo", saldo_inicial="10000")
    comida = _categoria(cliente, "Comida", "gasto")

    _registrar(cliente, efectivo, comida, monto="25000", fecha="2026-02-01")

    assert _saldo(cliente, efectivo) == "-15000.00"


def test_un_movimiento_solo_cambia_el_saldo_de_su_cuenta(cliente: TestClient):
    _cuenta(cliente)
    efectivo = _cuenta(
        cliente,
        nombre="Billetera",
        tipo="efectivo",
        saldo_inicial="80000.50",
        fecha_saldo_inicial="2026-02-15",
    )
    comida = _categoria(cliente, "Comida", "gasto")

    _registrar(cliente, efectivo, comida, monto="12000", fecha="2026-02-20")

    assert [(c["nombre"], c["saldo"]) for c in cliente.get("/cuentas").json()] == [
        ("Lulo Bank", "1500000.00"),
        ("Billetera", "68000.50"),
    ]


def test_cada_cuenta_cuenta_sus_movimientos_desde_su_propia_fecha_de_corte(cliente: TestClient):
    lulo = _cuenta(cliente)
    efectivo = _cuenta(
        cliente,
        nombre="Billetera",
        tipo="efectivo",
        saldo_inicial="80000.50",
        fecha_saldo_inicial="2026-02-15",
    )
    comida = _categoria(cliente, "Comida", "gasto")

    _registrar(cliente, lulo, comida, monto="20000", fecha="2026-02-01")
    _registrar(cliente, efectivo, comida, monto="12000", fecha="2026-02-01")

    assert [(c["nombre"], c["saldo"]) for c in cliente.get("/cuentas").json()] == [
        ("Lulo Bank", "1480000.00"),
        ("Billetera", "80000.50"),
    ]


def test_editar_el_monto_de_un_movimiento_cambia_el_saldo_de_la_cuenta(cliente: TestClient):
    lulo = _cuenta(cliente)
    gasto = _registrar(cliente, lulo, _categoria(cliente, "Comida", "gasto"), monto="20000")

    cliente.patch(f"/movimientos/{gasto['id']}", json={"monto": "35000"})

    assert _saldo(cliente, lulo) == "1465000.00"


def test_editar_la_fecha_de_un_movimiento_a_antes_de_la_fecha_de_corte_lo_saca_del_saldo(
    cliente: TestClient,
):
    lulo = _cuenta(cliente)
    gasto = _registrar(cliente, lulo, _categoria(cliente, "Comida", "gasto"), monto="20000")

    cliente.patch(f"/movimientos/{gasto['id']}", json={"fecha": "2025-12-31"})

    assert _saldo(cliente, lulo) == "1500000.00"


def test_editar_la_cuenta_de_un_movimiento_lo_pasa_del_saldo_de_una_cuenta_al_de_la_otra(
    cliente: TestClient,
):
    lulo = _cuenta(cliente)
    efectivo = _cuenta(cliente, nombre="Billetera", tipo="efectivo", saldo_inicial="80000")
    gasto = _registrar(cliente, lulo, _categoria(cliente, "Comida", "gasto"), monto="20000")

    cliente.patch(f"/movimientos/{gasto['id']}", json={"cuenta_id": efectivo["id"]})

    assert _saldo(cliente, lulo) == "1500000.00"
    assert _saldo(cliente, efectivo) == "60000.00"


def test_eliminar_un_movimiento_devuelve_el_saldo_de_la_cuenta_a_como_estaba(cliente: TestClient):
    lulo = _cuenta(cliente)
    gasto = _registrar(cliente, lulo, _categoria(cliente, "Comida", "gasto"), monto="20000")

    cliente.delete(f"/movimientos/{gasto['id']}")

    assert _saldo(cliente, lulo) == "1500000.00"


def test_mover_la_fecha_de_corte_de_la_cuenta_cambia_que_movimientos_cuentan_en_su_saldo(
    cliente: TestClient,
):
    lulo = _cuenta(cliente)
    comida = _categoria(cliente, "Comida", "gasto")
    _registrar(cliente, lulo, comida, monto="20000", fecha="2026-02-01")
    _registrar(cliente, lulo, comida, monto="5000", fecha="2026-03-01")

    respuesta = cliente.patch(f"/cuentas/{lulo['id']}", json={"fecha_saldo_inicial": "2026-02-15"})

    assert respuesta.json()["saldo"] == "1495000.00"


# --- Sesión y aislamiento entre usuarios ---


@pytest.mark.parametrize(
    ("metodo", "ruta"),
    [
        ("GET", "/movimientos"),
        ("POST", "/movimientos"),
        ("GET", f"/movimientos/{INEXISTENTE}"),
        ("PATCH", f"/movimientos/{INEXISTENTE}"),
        ("DELETE", f"/movimientos/{INEXISTENTE}"),
    ],
)
def test_sin_jwt_la_api_rechaza_cualquier_operacion_sobre_movimientos(
    anonimo: TestClient, metodo: str, ruta: str
):
    respuesta = anonimo.request(metodo, ruta, json={"monto": "20000"})

    assert respuesta.status_code == 401


def test_otro_usuario_no_ve_mis_movimientos_en_su_lista(
    cliente: TestClient, cliente_de_otro: TestClient
):
    _registrar(cliente, _cuenta(cliente), _categoria(cliente, "Comida", "gasto"))

    respuesta = cliente_de_otro.get("/movimientos")

    assert respuesta.status_code == 200
    assert respuesta.json() == []


def test_otro_usuario_no_puede_leer_mi_movimiento(cliente: TestClient, cliente_de_otro: TestClient):
    mio = _registrar(cliente, _cuenta(cliente), _categoria(cliente, "Comida", "gasto"))

    respuesta = cliente_de_otro.get(f"/movimientos/{mio['id']}")

    assert respuesta.status_code == 404
    assert respuesta.json() == {"detail": "El movimiento no existe"}


def test_otro_usuario_no_puede_editar_mi_movimiento(
    cliente: TestClient, cliente_de_otro: TestClient
):
    mio = _registrar(cliente, _cuenta(cliente), _categoria(cliente, "Comida", "gasto"))

    respuesta = cliente_de_otro.patch(f"/movimientos/{mio['id']}", json={"monto": "1"})

    assert respuesta.status_code == 404
    assert cliente.get(f"/movimientos/{mio['id']}").json() == mio


def test_otro_usuario_no_puede_eliminar_mi_movimiento(
    cliente: TestClient, cliente_de_otro: TestClient
):
    mio = _registrar(cliente, _cuenta(cliente), _categoria(cliente, "Comida", "gasto"))

    respuesta = cliente_de_otro.delete(f"/movimientos/{mio['id']}")

    assert respuesta.status_code == 404
    assert cliente.get(f"/movimientos/{mio['id']}").json() == mio


def test_registrar_un_movimiento_en_la_cuenta_de_otro_usuario_se_rechaza(
    cliente: TestClient, cliente_de_otro: TestClient
):
    cuenta_ajena = _cuenta(cliente_de_otro)
    comida = _categoria(cliente, "Comida", "gasto")

    respuesta = cliente.post(
        "/movimientos",
        json={
            "cuenta_id": cuenta_ajena["id"],
            "categoria_id": comida["id"],
            "tipo": "gasto",
            "monto": "20000",
            "fecha": "2026-02-01",
        },
    )

    assert respuesta.status_code == 422
    assert respuesta.json() == {"detail": "La cuenta del movimiento no existe"}
    assert cliente.get("/movimientos").json() == []
    assert cliente_de_otro.get(f"/cuentas/{cuenta_ajena['id']}").json()["saldo"] == "1500000.00"


def test_registrar_un_movimiento_con_la_categoria_de_otro_usuario_se_rechaza(
    cliente: TestClient, cliente_de_otro: TestClient
):
    lulo = _cuenta(cliente)
    categoria_ajena = _categoria(cliente_de_otro, "Comida", "gasto")

    respuesta = cliente.post(
        "/movimientos",
        json={
            "cuenta_id": lulo["id"],
            "categoria_id": categoria_ajena["id"],
            "tipo": "gasto",
            "monto": "20000",
            "fecha": "2026-02-01",
        },
    )

    assert respuesta.status_code == 422
    assert respuesta.json() == {"detail": "La categoría del movimiento no existe"}
    assert cliente.get("/movimientos").json() == []


def test_editar_un_movimiento_hacia_la_cuenta_de_otro_usuario_se_rechaza(
    cliente: TestClient, cliente_de_otro: TestClient
):
    mio = _registrar(cliente, _cuenta(cliente), _categoria(cliente, "Comida", "gasto"))
    cuenta_ajena = _cuenta(cliente_de_otro)

    respuesta = cliente.patch(f"/movimientos/{mio['id']}", json={"cuenta_id": cuenta_ajena["id"]})

    assert respuesta.status_code == 422
    assert respuesta.json() == {"detail": "La cuenta del movimiento no existe"}
    assert cliente.get(f"/movimientos/{mio['id']}").json() == mio


def test_editar_un_movimiento_hacia_la_categoria_de_otro_usuario_se_rechaza(
    cliente: TestClient, cliente_de_otro: TestClient
):
    mio = _registrar(cliente, _cuenta(cliente), _categoria(cliente, "Comida", "gasto"))
    categoria_ajena = _categoria(cliente_de_otro, "Mercado", "gasto")

    respuesta = cliente.patch(
        f"/movimientos/{mio['id']}", json={"categoria_id": categoria_ajena["id"]}
    )

    assert respuesta.status_code == 422
    assert respuesta.json() == {"detail": "La categoría del movimiento no existe"}
    assert cliente.get(f"/movimientos/{mio['id']}").json() == mio


# --- Filtros de la lista ---


def test_filtrar_por_cuenta_devuelve_solo_los_movimientos_de_esa_cuenta(cliente: TestClient):
    lulo = _cuenta(cliente)
    efectivo = _cuenta(cliente, nombre="Billetera", tipo="efectivo")
    comida = _categoria(cliente, "Comida", "gasto")
    _registrar(cliente, lulo, comida, descripcion="Mercado")
    empanadas = _registrar(cliente, efectivo, comida, descripcion="Empanadas", monto="8500")

    respuesta = cliente.get("/movimientos", params={"cuenta_id": efectivo["id"]})

    assert respuesta.status_code == 200
    assert respuesta.json() == [
        {
            "id": empanadas["id"],
            "cuenta_id": efectivo["id"],
            "categoria_id": comida["id"],
            "tipo": "gasto",
            "monto": "8500.00",
            "fecha": "2026-02-01",
            "descripcion": "Empanadas",
            "bolsillo_id": None,
            "recarga_bolsillo_id": None,
        }
    ]


def test_filtrar_por_categoria_devuelve_solo_los_movimientos_de_esa_categoria(
    cliente: TestClient,
):
    lulo = _cuenta(cliente)
    comida = _categoria(cliente, "Comida", "gasto")
    transporte = _categoria(cliente, "Transporte", "gasto")
    _registrar(cliente, lulo, comida, descripcion="Almuerzo")
    taxi = _registrar(cliente, lulo, transporte, descripcion="Taxi", monto="12000")

    respuesta = cliente.get("/movimientos", params={"categoria_id": transporte["id"]})

    assert respuesta.status_code == 200
    assert respuesta.json() == [
        {
            "id": taxi["id"],
            "cuenta_id": lulo["id"],
            "categoria_id": transporte["id"],
            "tipo": "gasto",
            "monto": "12000.00",
            "fecha": "2026-02-01",
            "descripcion": "Taxi",
            "bolsillo_id": None,
            "recarga_bolsillo_id": None,
        }
    ]


def test_filtrar_por_tipo_y_por_varias_categorias(cliente: TestClient):
    cuenta = _cuenta(cliente)
    comida = _categoria(cliente, "Comida", "gasto")
    ocio = _categoria(cliente, "Ocio", "gasto")
    ropa = _categoria(cliente, "Ropa", "gasto")
    salario = _categoria(cliente, "Salario", "ingreso")
    for categoria in (comida, ocio, ropa, salario):
        _registrar(cliente, cuenta, categoria, descripcion=categoria["nombre"])

    def filtrar(**filtros: str | list[str]) -> set[str]:
        return set(_descripciones(cliente.get("/movimientos", params=filtros)))

    assert filtrar(tipo="gasto") == {"Comida", "Ocio", "Ropa"}
    assert filtrar(tipo="ingreso") == {"Salario"}
    assert filtrar(categoria_id=[comida["id"], ocio["id"]]) == {"Comida", "Ocio"}
    assert filtrar(categoria_id=[comida["id"], salario["id"]], tipo="gasto") == {"Comida"}


def _un_movimiento_por_fecha(cliente: TestClient, *fechas: str) -> None:
    """Registra, en el orden dado, un gasto por fecha, con la fecha como descripción."""
    lulo = _cuenta(cliente)
    comida = _categoria(cliente, "Comida", "gasto")
    for fecha in fechas:
        _registrar(cliente, lulo, comida, fecha=fecha, descripcion=fecha)


def _descripciones(respuesta: Response) -> list[str]:
    """Las descripciones de los Movimientos de una lista, en el orden en que llegaron."""
    assert respuesta.status_code == 200, respuesta.text
    return [m["descripcion"] for m in respuesta.json()]


def test_filtrar_solo_con_fecha_desde_devuelve_los_movimientos_de_esa_fecha_en_adelante(
    cliente: TestClient,
):
    _un_movimiento_por_fecha(cliente, "2026-01-31", "2026-02-01", "2026-02-02", "2026-03-15")

    respuesta = cliente.get("/movimientos", params={"fecha_desde": "2026-02-01"})

    assert _descripciones(respuesta) == ["2026-03-15", "2026-02-02", "2026-02-01"]


def test_filtrar_solo_con_fecha_hasta_devuelve_los_movimientos_hasta_esa_fecha(
    cliente: TestClient,
):
    _un_movimiento_por_fecha(cliente, "2026-01-15", "2026-02-27", "2026-02-28", "2026-03-01")

    respuesta = cliente.get("/movimientos", params={"fecha_hasta": "2026-02-28"})

    assert _descripciones(respuesta) == ["2026-02-28", "2026-02-27", "2026-01-15"]


def test_filtrar_con_fecha_desde_posterior_a_fecha_hasta_se_rechaza(cliente: TestClient):
    _un_movimiento_por_fecha(cliente, "2026-02-15")

    respuesta = cliente.get(
        "/movimientos", params={"fecha_desde": "2026-03-01", "fecha_hasta": "2026-02-28"}
    )

    assert respuesta.status_code == 422
    assert respuesta.json() == {
        "detail": "La fecha «desde» no puede ser posterior a la fecha «hasta»"
    }


def test_filtrar_por_rango_de_fechas_incluye_los_movimientos_de_las_dos_fechas_del_rango(
    cliente: TestClient,
):
    _un_movimiento_por_fecha(
        cliente, "2026-01-31", "2026-02-01", "2026-02-14", "2026-02-28", "2026-03-01"
    )

    respuesta = cliente.get(
        "/movimientos", params={"fecha_desde": "2026-02-01", "fecha_hasta": "2026-02-28"}
    )

    assert _descripciones(respuesta) == ["2026-02-28", "2026-02-14", "2026-02-01"]


def test_filtrar_con_la_misma_fecha_desde_y_hasta_devuelve_los_movimientos_de_ese_dia(
    cliente: TestClient,
):
    _un_movimiento_por_fecha(cliente, "2026-02-13", "2026-02-14", "2026-02-15")

    respuesta = cliente.get(
        "/movimientos", params={"fecha_desde": "2026-02-14", "fecha_hasta": "2026-02-14"}
    )

    assert _descripciones(respuesta) == ["2026-02-14"]


def test_filtrar_por_un_rango_sin_movimientos_devuelve_una_lista_vacia(cliente: TestClient):
    _un_movimiento_por_fecha(cliente, "2026-01-31", "2026-03-01")

    respuesta = cliente.get(
        "/movimientos", params={"fecha_desde": "2026-02-01", "fecha_hasta": "2026-02-28"}
    )

    assert respuesta.status_code == 200
    assert respuesta.json() == []


def test_los_cuatro_filtros_combinados_devuelven_solo_los_movimientos_que_cumplen_todos(
    cliente: TestClient,
):
    lulo = _cuenta(cliente)
    efectivo = _cuenta(cliente, nombre="Billetera", tipo="efectivo")
    comida = _categoria(cliente, "Comida", "gasto")
    transporte = _categoria(cliente, "Transporte", "gasto")
    _registrar(cliente, lulo, comida, fecha="2026-01-31", descripcion="Antes del rango")
    almuerzo = _registrar(cliente, lulo, comida, fecha="2026-02-10", descripcion="Almuerzo")
    _registrar(cliente, efectivo, comida, fecha="2026-02-12", descripcion="Otra cuenta")
    _registrar(cliente, lulo, transporte, fecha="2026-02-15", descripcion="Otra categoría")
    cena = _registrar(cliente, lulo, comida, fecha="2026-02-20", monto="35000", descripcion="Cena")
    _registrar(cliente, lulo, comida, fecha="2026-03-01", descripcion="Después del rango")

    respuesta = cliente.get(
        "/movimientos",
        params={
            "fecha_desde": "2026-02-01",
            "fecha_hasta": "2026-02-28",
            "categoria_id": comida["id"],
            "cuenta_id": lulo["id"],
        },
    )

    assert respuesta.status_code == 200
    assert respuesta.json() == [
        {
            "id": cena["id"],
            "cuenta_id": lulo["id"],
            "categoria_id": comida["id"],
            "tipo": "gasto",
            "monto": "35000.00",
            "fecha": "2026-02-20",
            "descripcion": "Cena",
            "bolsillo_id": None,
            "recarga_bolsillo_id": None,
        },
        {
            "id": almuerzo["id"],
            "cuenta_id": lulo["id"],
            "categoria_id": comida["id"],
            "tipo": "gasto",
            "monto": "20000.00",
            "fecha": "2026-02-10",
            "descripcion": "Almuerzo",
            "bolsillo_id": None,
            "recarga_bolsillo_id": None,
        },
    ]


def test_filtrar_por_cuenta_y_categoria_a_la_vez_devuelve_solo_los_que_son_de_las_dos(
    cliente: TestClient,
):
    lulo = _cuenta(cliente)
    efectivo = _cuenta(cliente, nombre="Billetera", tipo="efectivo")
    comida = _categoria(cliente, "Comida", "gasto")
    salario = _categoria(cliente, "Salario", "ingreso")
    _registrar(cliente, lulo, comida, descripcion="Mercado")
    _registrar(cliente, lulo, salario, descripcion="Quincena")
    _registrar(cliente, efectivo, comida, descripcion="Empanadas")
    _registrar(cliente, efectivo, salario, descripcion="Pago en efectivo")

    respuesta = cliente.get(
        "/movimientos", params={"cuenta_id": efectivo["id"], "categoria_id": salario["id"]}
    )

    assert _descripciones(respuesta) == ["Pago en efectivo"]


def test_la_lista_filtrada_sigue_yendo_del_movimiento_mas_reciente_al_mas_antiguo(
    cliente: TestClient,
):
    lulo = _cuenta(cliente)
    efectivo = _cuenta(cliente, nombre="Billetera", tipo="efectivo")
    comida = _categoria(cliente, "Comida", "gasto")
    _registrar(cliente, efectivo, comida, fecha="2026-02-05", descripcion="Desayuno del 5")
    _registrar(cliente, lulo, comida, fecha="2026-02-09", descripcion="De otra cuenta")
    _registrar(cliente, efectivo, comida, fecha="2026-01-20", descripcion="Enero")
    _registrar(cliente, efectivo, comida, fecha="2026-02-05", descripcion="Almuerzo del 5")
    _registrar(cliente, efectivo, comida, fecha="2026-02-18", descripcion="Febrero 18")

    respuesta = cliente.get("/movimientos", params={"cuenta_id": efectivo["id"]})

    assert _descripciones(respuesta) == [
        "Febrero 18",
        "Almuerzo del 5",
        "Desayuno del 5",
        "Enero",
    ]


@pytest.mark.parametrize(
    "filtros",
    [
        pytest.param({"fecha_desde": "ayer"}, id="fecha_desde que no es una fecha"),
        pytest.param({"fecha_desde": "2026-02-30"}, id="fecha_desde que no existe"),
        pytest.param({"fecha_hasta": "28/02/2026"}, id="fecha_hasta en otro formato"),
        pytest.param({"fecha_hasta": ""}, id="fecha_hasta vacía"),
        pytest.param({"categoria_id": "comida"}, id="categoria_id que no es un id"),
        pytest.param({"cuenta_id": "123"}, id="cuenta_id que no es un id"),
    ],
)
def test_filtrar_con_una_fecha_o_un_id_mal_formado_se_rechaza(cliente: TestClient, filtros: dict):
    _un_movimiento_por_fecha(cliente, "2026-02-15")

    respuesta = cliente.get("/movimientos", params=filtros)

    assert respuesta.status_code == 422


@pytest.mark.parametrize("filtro", ["cuenta_id", "categoria_id"])
def test_filtrar_por_una_cuenta_o_categoria_que_no_existe_devuelve_una_lista_vacia(
    cliente: TestClient, filtro: str
):
    _un_movimiento_por_fecha(cliente, "2026-02-15")

    respuesta = cliente.get("/movimientos", params={filtro: INEXISTENTE})

    assert respuesta.status_code == 200
    assert respuesta.json() == []


def test_filtrar_por_la_cuenta_de_otro_usuario_devuelve_una_lista_vacia(
    cliente: TestClient, cliente_de_otro: TestClient
):
    _registrar(cliente, _cuenta(cliente), _categoria(cliente, "Comida", "gasto"))
    cuenta_ajena = _cuenta(cliente_de_otro)
    _registrar(cliente_de_otro, cuenta_ajena, _categoria(cliente_de_otro, "Comida", "gasto"))

    respuesta = cliente.get("/movimientos", params={"cuenta_id": cuenta_ajena["id"]})

    assert respuesta.status_code == 200
    assert respuesta.json() == []


def test_filtrar_por_la_categoria_de_otro_usuario_devuelve_una_lista_vacia(
    cliente: TestClient, cliente_de_otro: TestClient
):
    _registrar(cliente, _cuenta(cliente), _categoria(cliente, "Comida", "gasto"))
    categoria_ajena = _categoria(cliente_de_otro, "Comida", "gasto")
    _registrar(cliente_de_otro, _cuenta(cliente_de_otro), categoria_ajena)

    respuesta = cliente.get("/movimientos", params={"categoria_id": categoria_ajena["id"]})

    assert respuesta.status_code == 200
    assert respuesta.json() == []


def test_la_lista_filtrada_por_fechas_no_incluye_los_movimientos_de_otro_usuario(
    cliente: TestClient, cliente_de_otro: TestClient
):
    mio = _registrar(
        cliente, _cuenta(cliente), _categoria(cliente, "Comida", "gasto"), fecha="2026-02-10"
    )
    _registrar(
        cliente_de_otro,
        _cuenta(cliente_de_otro),
        _categoria(cliente_de_otro, "Comida", "gasto"),
        fecha="2026-02-10",
    )

    respuesta = cliente.get(
        "/movimientos", params={"fecha_desde": "2026-02-01", "fecha_hasta": "2026-02-28"}
    )

    assert respuesta.status_code == 200
    assert respuesta.json() == [mio]


def test_sin_jwt_la_api_rechaza_listar_movimientos_con_filtros(anonimo: TestClient):
    respuesta = anonimo.get(
        "/movimientos", params={"fecha_desde": "2026-02-01", "cuenta_id": INEXISTENTE}
    )

    assert respuesta.status_code == 401


def test_limite_devuelve_solo_los_movimientos_mas_recientes(cliente: TestClient):
    _un_movimiento_por_fecha(cliente, "2026-02-01", "2026-02-02", "2026-02-03")

    respuesta = cliente.get("/movimientos", params={"limite": 2})

    assert _descripciones(respuesta) == ["2026-02-03", "2026-02-02"]


@pytest.mark.parametrize("limite", ["0", "-1", "501", "muchos"])
def test_un_limite_fuera_de_rango_se_rechaza(cliente: TestClient, limite: str):
    respuesta = cliente.get("/movimientos", params={"limite": limite})

    assert respuesta.status_code == 422


# --- Servicios compartidos ---


def _usuario_dominio(usuario: UsuarioDePrueba) -> Usuario:
    return Usuario(id=UUID(usuario.id), email=usuario.email)


def _bolsillo(cliente: TestClient, categoria_id: str, nombre: str = "Mercado") -> dict:
    respuesta = cliente.post(
        "/bolsillos",
        json={"nombre": nombre, "categoria_id": categoria_id, "fecha_inicio": "2026-01-01"},
    )
    assert respuesta.status_code == 201, respuesta.text
    return respuesta.json()


def _tarjeta(cliente: TestClient) -> dict:
    respuesta = cliente.post(
        "/deudas",
        json={
            "nombre": "Visa",
            "tipo_deuda": "tarjeta_de_credito",
            "saldo_inicial": "-500000",
            "fecha_saldo_inicial": "2026-01-01",
            "tasa_ea": "0.245",
            "cuota": "150000",
            "dia_de_pago": 15,
            "dia_de_corte": 20,
            "cuota_de_manejo": "12000",
        },
    )
    assert respuesta.status_code == 201, respuesta.text
    return respuesta.json()


def test_crear_movimiento_con_commit_false_permite_rollback_y_commit(
    cliente: TestClient, usuario: UsuarioDePrueba
):
    lulo = _cuenta(cliente)
    comida = _categoria(cliente, "Comida", "gasto")
    datos = MovimientoNuevo(
        cuenta_id=UUID(lulo["id"]),
        categoria_id=UUID(comida["id"]),
        tipo=TipoDeCategoria.GASTO,
        monto=Decimal("18000.00"),
        fecha=date(2026, 2, 10),
        descripcion="Almuerzo",
    )

    with Session(get_engine()) as sesion:
        creado = crear_movimiento(sesion, _usuario_dominio(usuario), datos, commit=False)
        assert creado.id is not None
        sesion.rollback()
    assert cliente.get("/movimientos").json() == []

    with Session(get_engine()) as sesion:
        creado = crear_movimiento(sesion, _usuario_dominio(usuario), datos, commit=False)
        movimiento_id = str(creado.id)
        sesion.commit()
    assert cliente.get(f"/movimientos/{movimiento_id}").json() == {
        "id": movimiento_id,
        "cuenta_id": lulo["id"],
        "categoria_id": comida["id"],
        "tipo": "gasto",
        "monto": "18000.00",
        "fecha": "2026-02-10",
        "descripcion": "Almuerzo",
        "bolsillo_id": None,
        "recarga_bolsillo_id": None,
    }


def test_modificar_movimiento_con_commit_false_permite_rollback_y_commit(
    cliente: TestClient, usuario: UsuarioDePrueba
):
    registrado = _registrar(
        cliente, _cuenta(cliente), _categoria(cliente, "Comida", "gasto"), descripcion="Original"
    )
    edicion = MovimientoEditado(monto=Decimal("25000.00"), descripcion=None)

    with Session(get_engine()) as sesion:
        modificar_movimiento(
            sesion, _usuario_dominio(usuario), UUID(registrado["id"]), edicion, commit=False
        )
        sesion.rollback()
    assert cliente.get(f"/movimientos/{registrado['id']}").json() == registrado

    with Session(get_engine()) as sesion:
        modificar_movimiento(
            sesion, _usuario_dominio(usuario), UUID(registrado["id"]), edicion, commit=False
        )
        sesion.commit()
    actual = cliente.get(f"/movimientos/{registrado['id']}").json()
    assert actual["monto"] == "25000.00"
    # Un `None` explícito en un campo distinto de `bolsillo_id` se ignora.
    assert actual["descripcion"] == "Original"


def test_servicios_validan_propiedad_y_coherencia_de_tipo(
    cliente: TestClient,
    cliente_de_otro: TestClient,
    usuario: UsuarioDePrueba,
):
    cuenta = _cuenta(cliente)
    cuenta_ajena = _cuenta(cliente_de_otro)
    comida = _categoria(cliente, "Comida", "gasto")
    comida_ajena = _categoria(cliente_de_otro, "Comida", "gasto")
    salario = _categoria(cliente, "Salario", "ingreso")
    bolsillo_ajeno = _bolsillo(cliente_de_otro, comida_ajena["id"])
    ajeno = _registrar(cliente_de_otro, cuenta_ajena, comida_ajena)
    mio = _registrar(cliente, cuenta, comida)
    dominio = _usuario_dominio(usuario)

    with Session(get_engine()) as sesion:
        with pytest.raises(HTTPException) as exc:
            crear_movimiento(
                sesion,
                dominio,
                MovimientoNuevo(
                    cuenta_id=UUID(cuenta_ajena["id"]),
                    categoria_id=UUID(comida["id"]),
                    tipo=TipoDeCategoria.GASTO,
                    monto=Decimal("1000.00"),
                    fecha=date(2026, 2, 1),
                ),
            )
        assert exc.value.status_code == 422
        assert exc.value.detail == "La cuenta del movimiento no existe"

        with pytest.raises(HTTPException) as exc:
            crear_movimiento(
                sesion,
                dominio,
                MovimientoNuevo(
                    cuenta_id=UUID(cuenta["id"]),
                    categoria_id=UUID(comida_ajena["id"]),
                    tipo=TipoDeCategoria.GASTO,
                    monto=Decimal("1000.00"),
                    fecha=date(2026, 2, 1),
                ),
            )
        assert exc.value.status_code == 422
        assert exc.value.detail == "La categoría del movimiento no existe"

        with pytest.raises(HTTPException) as exc:
            crear_movimiento(
                sesion,
                dominio,
                MovimientoNuevo(
                    cuenta_id=UUID(cuenta["id"]),
                    categoria_id=UUID(comida["id"]),
                    tipo=TipoDeCategoria.GASTO,
                    monto=Decimal("1000.00"),
                    fecha=date(2026, 2, 1),
                    bolsillo_id=UUID(bolsillo_ajeno["id"]),
                ),
            )
        assert exc.value.status_code == 422
        assert exc.value.detail == "El bolsillo del movimiento no existe"

        with pytest.raises(HTTPException) as exc:
            crear_movimiento(
                sesion,
                dominio,
                MovimientoNuevo(
                    cuenta_id=UUID(cuenta["id"]),
                    categoria_id=UUID(salario["id"]),
                    tipo=TipoDeCategoria.GASTO,
                    monto=Decimal("1000.00"),
                    fecha=date(2026, 2, 1),
                ),
            )
        assert exc.value.status_code == 422
        assert exc.value.detail == (
            "La categoría «Salario» es de ingreso: no sirve para un movimiento de gasto"
        )

        with pytest.raises(HTTPException) as exc:
            modificar_movimiento(
                sesion, dominio, UUID(ajeno["id"]), MovimientoEditado(monto=Decimal("500.00"))
            )
        assert exc.value.status_code == 404
        assert exc.value.detail == "El movimiento no existe"

        with pytest.raises(HTTPException) as exc:
            modificar_movimiento(
                sesion, dominio, UUID(mio["id"]), MovimientoEditado(tipo=TipoDeCategoria.INGRESO)
            )
        assert exc.value.status_code == 422
        assert exc.value.detail == (
            "La categoría «Comida» es de gasto: no sirve para un movimiento de ingreso"
        )


def test_servicios_validan_bolsillo_y_permiten_desvincular_con_none(
    cliente: TestClient, usuario: UsuarioDePrueba
):
    cuenta = _cuenta(cliente)
    comida = _categoria(cliente, "Comida", "gasto")
    transporte = _categoria(cliente, "Transporte", "gasto")
    salario = _categoria(cliente, "Salario", "ingreso")
    bolsillo = _bolsillo(cliente, comida["id"])
    dominio = _usuario_dominio(usuario)

    with Session(get_engine()) as sesion:
        with pytest.raises(HTTPException) as exc:
            crear_movimiento(
                sesion,
                dominio,
                MovimientoNuevo(
                    cuenta_id=UUID(cuenta["id"]),
                    categoria_id=UUID(salario["id"]),
                    tipo=TipoDeCategoria.INGRESO,
                    monto=Decimal("10000.00"),
                    fecha=date(2026, 2, 1),
                    bolsillo_id=UUID(bolsillo["id"]),
                ),
            )
        assert exc.value.status_code == 422
        assert exc.value.detail == "Solo un gasto se descuenta de un bolsillo"

        with pytest.raises(HTTPException) as exc:
            crear_movimiento(
                sesion,
                dominio,
                MovimientoNuevo(
                    cuenta_id=UUID(cuenta["id"]),
                    categoria_id=UUID(transporte["id"]),
                    tipo=TipoDeCategoria.GASTO,
                    monto=Decimal("10000.00"),
                    fecha=date(2026, 2, 1),
                    bolsillo_id=UUID(bolsillo["id"]),
                ),
            )
        assert exc.value.status_code == 422
        assert exc.value.detail == "El bolsillo «Mercado» no es de la categoría «Transporte»"

        creado = crear_movimiento(
            sesion,
            dominio,
            MovimientoNuevo(
                cuenta_id=UUID(cuenta["id"]),
                categoria_id=UUID(comida["id"]),
                tipo=TipoDeCategoria.GASTO,
                monto=Decimal("15000.00"),
                fecha=date(2026, 2, 1),
                bolsillo_id=UUID(bolsillo["id"]),
            ),
        )
        assert str(creado.bolsillo_id) == bolsillo["id"]

        editado = modificar_movimiento(
            sesion, dominio, creado.id, MovimientoEditado(bolsillo_id=None)
        )
        assert editado.bolsillo_id is None


def test_servicios_sincronizan_y_bloquean_recargas_de_bolsillo(
    cliente: TestClient, usuario: UsuarioDePrueba
):
    cuenta = _cuenta(cliente)
    comida = _categoria(cliente, "Comida", "gasto")
    salario = _categoria(cliente, "Salario", "ingreso")
    bolsillo = _bolsillo(cliente, comida["id"])
    dominio = _usuario_dominio(usuario)

    with Session(get_engine()) as sesion:
        with pytest.raises(HTTPException) as exc:
            crear_movimiento(
                sesion,
                dominio,
                MovimientoNuevo(
                    cuenta_id=UUID(cuenta["id"]),
                    categoria_id=UUID(comida["id"]),
                    tipo=TipoDeCategoria.GASTO,
                    monto=Decimal("10000.00"),
                    fecha=date(2026, 2, 1),
                    recarga_bolsillo_id=UUID(bolsillo["id"]),
                ),
            )
        assert exc.value.status_code == 422
        assert exc.value.detail == "Solo un ingreso recarga un bolsillo"

    recarga_datos = MovimientoNuevo(
        cuenta_id=UUID(cuenta["id"]),
        categoria_id=UUID(salario["id"]),
        tipo=TipoDeCategoria.INGRESO,
        monto=Decimal("50000.00"),
        fecha=date(2026, 2, 5),
        recarga_bolsillo_id=UUID(bolsillo["id"]),
    )
    with Session(get_engine()) as sesion:
        crear_movimiento(sesion, dominio, recarga_datos, commit=False)
        sesion.rollback()
    assert cliente.get("/movimientos").json() == []
    with Session(get_engine()) as sesion:
        assert sesion.scalars(select(Recarga)).all() == []

    with Session(get_engine()) as sesion:
        ingreso = crear_movimiento(sesion, dominio, recarga_datos)
        ingreso_id = ingreso.id

    with Session(get_engine()) as sesion:
        modificar_movimiento(
            sesion,
            dominio,
            ingreso_id,
            MovimientoEditado(monto=Decimal("75000.00"), fecha=date(2026, 2, 8)),
        )
    with Session(get_engine()) as sesion:
        recarga = sesion.scalar(select(Recarga).where(Recarga.movimiento_id == ingreso_id))
        assert recarga is not None
        assert recarga.monto == Decimal("75000.00")
        assert recarga.fecha == date(2026, 2, 8)

    with Session(get_engine()) as sesion:
        with pytest.raises(HTTPException) as exc:
            modificar_movimiento(
                sesion,
                dominio,
                ingreso_id,
                MovimientoEditado(tipo=TipoDeCategoria.GASTO, categoria_id=UUID(comida["id"])),
            )
        assert exc.value.status_code == 422
        assert exc.value.detail == (
            "Este ingreso recargó un bolsillo: para volverlo gasto, elimínalo y regístralo"
        )


def test_servicios_validan_sobrepago_y_cuota_de_manejo_en_deuda(
    cliente: TestClient, usuario: UsuarioDePrueba
):
    lulo = _cuenta(cliente)
    tarjeta = _tarjeta(cliente)
    comida = _categoria(cliente, "Comida", "gasto")
    pago = _categoria(cliente, "Pago deuda", "ingreso")
    dominio = _usuario_dominio(usuario)

    with Session(get_engine()) as sesion:
        with pytest.raises(HTTPException) as exc:
            crear_movimiento(
                sesion,
                dominio,
                MovimientoNuevo(
                    cuenta_id=UUID(lulo["id"]),
                    categoria_id=UUID(comida["id"]),
                    tipo=TipoDeCategoria.GASTO,
                    monto=Decimal("12000.00"),
                    fecha=date(2026, 2, 20),
                    cuota_de_manejo_del_corte=date(2026, 2, 20),
                ),
            )
        assert exc.value.status_code == 422
        assert exc.value.detail == "La cuota de manejo es un gasto de la tarjeta"

        with pytest.raises(HTTPException) as exc:
            crear_movimiento(
                sesion,
                dominio,
                MovimientoNuevo(
                    cuenta_id=UUID(tarjeta["id"]),
                    categoria_id=UUID(pago["id"]),
                    tipo=TipoDeCategoria.INGRESO,
                    monto=Decimal("600000.00"),
                    fecha=date(2026, 2, 10),
                ),
            )
        assert exc.value.status_code == 422
        assert exc.value.detail == "Solo debes $ 500.000"

    cuota_datos = MovimientoNuevo(
        cuenta_id=UUID(tarjeta["id"]),
        categoria_id=UUID(comida["id"]),
        tipo=TipoDeCategoria.GASTO,
        monto=Decimal("12000.00"),
        fecha=date(2026, 2, 20),
        cuota_de_manejo_del_corte=date(2026, 2, 20),
    )
    with Session(get_engine()) as sesion:
        crear_movimiento(sesion, dominio, cuota_datos, commit=False)
        sesion.rollback()
    with Session(get_engine()) as sesion:
        deuda = sesion.get(Deuda, UUID(tarjeta["id"]))
        assert deuda is not None
        assert deuda.ultimo_corte_atendido is None

    with Session(get_engine()) as sesion:
        crear_movimiento(sesion, dominio, cuota_datos)
        deuda = sesion.get(Deuda, UUID(tarjeta["id"]))
        assert deuda is not None
        assert deuda.ultimo_corte_atendido == date(2026, 2, 20)

    with Session(get_engine()) as sesion:
        abono = crear_movimiento(
            sesion,
            dominio,
            MovimientoNuevo(
                cuenta_id=UUID(tarjeta["id"]),
                categoria_id=UUID(pago["id"]),
                tipo=TipoDeCategoria.INGRESO,
                monto=Decimal("300000.00"),
                fecha=date(2026, 2, 21),
            ),
        )
        abono_id = abono.id

    with Session(get_engine()) as sesion:
        with pytest.raises(HTTPException) as exc:
            modificar_movimiento(
                sesion,
                dominio,
                abono_id,
                MovimientoEditado(monto=Decimal("600000.00")),
            )
        assert exc.value.status_code == 422
        assert exc.value.detail == "Solo debes $ 512.000"
