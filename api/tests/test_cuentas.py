from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient

LULO = {
    "nombre": "Lulo Bank",
    "tipo": "digital",
    "saldo_inicial": "1500000",
    "fecha_saldo_inicial": "2026-01-01",
}
EFECTIVO = {
    "nombre": "Billetera",
    "tipo": "efectivo",
    "saldo_inicial": "80000.50",
    "fecha_saldo_inicial": "2026-02-15",
}
INEXISTENTE = "00000000-0000-4000-8000-000000000000"


def test_crear_una_cuenta_devuelve_la_cuenta_creada(cliente: TestClient):
    respuesta = cliente.post("/cuentas", json=LULO)

    assert respuesta.status_code == 201
    cuenta = respuesta.json()
    assert cuenta["id"]
    assert cuenta["nombre"] == "Lulo Bank"
    assert cuenta["tipo"] == "digital"
    assert cuenta["saldo_inicial"] == "1500000.00"
    assert cuenta["fecha_saldo_inicial"] == "2026-01-01"


def test_una_cuenta_nueva_con_saldo_inicial_de_1500000_muestra_saldo_1500000(cliente: TestClient):
    cuenta = cliente.post("/cuentas", json=LULO).json()

    assert cuenta["saldo"] == "1500000.00"


def test_listar_devuelve_mis_cuentas_con_su_saldo_en_orden_de_creacion(cliente: TestClient):
    lulo = cliente.post("/cuentas", json=LULO).json()
    efectivo = cliente.post("/cuentas", json=EFECTIVO).json()

    respuesta = cliente.get("/cuentas")

    assert respuesta.status_code == 200
    assert respuesta.json() == [
        {
            "id": lulo["id"],
            "nombre": "Lulo Bank",
            "tipo": "digital",
            "saldo_inicial": "1500000.00",
            "fecha_saldo_inicial": "2026-01-01",
            "color": "pizarra",
            "saldo": "1500000.00",
        },
        {
            "id": efectivo["id"],
            "nombre": "Billetera",
            "tipo": "efectivo",
            "saldo_inicial": "80000.50",
            "fecha_saldo_inicial": "2026-02-15",
            "color": "pizarra",
            "saldo": "80000.50",
        },
    ]


def test_leer_una_cuenta_la_devuelve_con_su_saldo(cliente: TestClient):
    creada = cliente.post("/cuentas", json=LULO).json()

    respuesta = cliente.get(f"/cuentas/{creada['id']}")

    assert respuesta.status_code == 200
    assert respuesta.json() == {
        "id": creada["id"],
        "nombre": "Lulo Bank",
        "tipo": "digital",
        "saldo_inicial": "1500000.00",
        "fecha_saldo_inicial": "2026-01-01",
        "color": "pizarra",
        "saldo": "1500000.00",
    }


def test_leer_una_cuenta_que_no_existe_responde_404(cliente: TestClient):
    respuesta = cliente.get(f"/cuentas/{INEXISTENTE}")

    assert respuesta.status_code == 404


def test_editar_el_nombre_de_una_cuenta_conserva_lo_demas(cliente: TestClient):
    creada = cliente.post("/cuentas", json=LULO).json()

    respuesta = cliente.patch(f"/cuentas/{creada['id']}", json={"nombre": "Lulo"})

    assert respuesta.status_code == 200
    assert respuesta.json() == {
        "id": creada["id"],
        "nombre": "Lulo",
        "tipo": "digital",
        "saldo_inicial": "1500000.00",
        "fecha_saldo_inicial": "2026-01-01",
        "color": "pizarra",
        "saldo": "1500000.00",
    }
    assert cliente.get(f"/cuentas/{creada['id']}").json()["nombre"] == "Lulo"


def test_editar_el_saldo_inicial_de_una_cuenta_cambia_su_saldo(cliente: TestClient):
    creada = cliente.post("/cuentas", json=LULO).json()

    respuesta = cliente.patch(f"/cuentas/{creada['id']}", json={"saldo_inicial": "1750000.25"})

    assert respuesta.status_code == 200
    assert respuesta.json() == {
        "id": creada["id"],
        "nombre": "Lulo Bank",
        "tipo": "digital",
        "saldo_inicial": "1750000.25",
        "fecha_saldo_inicial": "2026-01-01",
        "color": "pizarra",
        "saldo": "1750000.25",
    }


def test_editar_la_fecha_de_corte_de_una_cuenta_conserva_lo_demas(cliente: TestClient):
    creada = cliente.post("/cuentas", json=LULO).json()

    respuesta = cliente.patch(
        f"/cuentas/{creada['id']}", json={"fecha_saldo_inicial": "2026-03-10"}
    )

    assert respuesta.status_code == 200
    assert respuesta.json() == {
        "id": creada["id"],
        "nombre": "Lulo Bank",
        "tipo": "digital",
        "saldo_inicial": "1500000.00",
        "fecha_saldo_inicial": "2026-03-10",
        "color": "pizarra",
        "saldo": "1500000.00",
    }


def test_el_tipo_de_una_cuenta_no_se_puede_editar(cliente: TestClient):
    creada = cliente.post("/cuentas", json=LULO).json()

    respuesta = cliente.patch(f"/cuentas/{creada['id']}", json={"tipo": "efectivo"})

    assert respuesta.status_code == 422
    assert cliente.get(f"/cuentas/{creada['id']}").json()["tipo"] == "digital"


def test_editar_una_cuenta_que_no_existe_responde_404(cliente: TestClient):
    respuesta = cliente.patch(f"/cuentas/{INEXISTENTE}", json={"nombre": "Lulo"})

    assert respuesta.status_code == 404


def test_eliminar_una_cuenta_la_quita_de_la_lista(cliente: TestClient):
    creada = cliente.post("/cuentas", json=LULO).json()

    respuesta = cliente.delete(f"/cuentas/{creada['id']}")

    assert respuesta.status_code == 204
    assert cliente.get("/cuentas").json() == []
    assert cliente.get(f"/cuentas/{creada['id']}").status_code == 404


def test_eliminar_una_cuenta_que_no_existe_responde_404(cliente: TestClient):
    respuesta = cliente.delete(f"/cuentas/{INEXISTENTE}")

    assert respuesta.status_code == 404


# --- Valores por defecto y validación ---


def test_una_cuenta_creada_sin_saldo_inicial_arranca_en_cero_con_fecha_de_corte_de_hoy(
    cliente: TestClient,
):
    respuesta = cliente.post("/cuentas", json={"nombre": "Billetera", "tipo": "efectivo"})

    assert respuesta.status_code == 201
    cuenta = respuesta.json()
    assert cuenta["saldo_inicial"] == "0.00"
    assert cuenta["saldo"] == "0.00"
    hoy_en_colombia = datetime.now(ZoneInfo("America/Bogota")).date()
    assert cuenta["fecha_saldo_inicial"] == hoy_en_colombia.isoformat()


def test_el_saldo_inicial_puede_ser_negativo(cliente: TestClient):
    respuesta = cliente.post("/cuentas", json=LULO | {"saldo_inicial": "-25000.75"})

    assert respuesta.status_code == 201
    assert respuesta.json()["saldo"] == "-25000.75"


def test_el_nombre_de_una_cuenta_se_guarda_sin_espacios_alrededor(cliente: TestClient):
    respuesta = cliente.post("/cuentas", json=LULO | {"nombre": "  Lulo Bank  "})

    assert respuesta.status_code == 201
    assert respuesta.json()["nombre"] == "Lulo Bank"


@pytest.mark.parametrize("nombre", ["", "   ", "x" * 81])
def test_crear_una_cuenta_con_nombre_vacio_o_demasiado_largo_se_rechaza(
    cliente: TestClient, nombre: str
):
    respuesta = cliente.post("/cuentas", json=LULO | {"nombre": nombre})

    assert respuesta.status_code == 422
    assert cliente.get("/cuentas").json() == []


def test_crear_una_cuenta_con_un_tipo_invalido_se_rechaza(cliente: TestClient):
    respuesta = cliente.post("/cuentas", json=LULO | {"tipo": "deuda"})

    assert respuesta.status_code == 422


@pytest.mark.parametrize("saldo_inicial", ["100.123", "1000000000000.00", "mucho"])
def test_crear_una_cuenta_con_un_saldo_inicial_que_no_es_un_monto_valido_se_rechaza(
    cliente: TestClient, saldo_inicial: str
):
    respuesta = cliente.post("/cuentas", json=LULO | {"saldo_inicial": saldo_inicial})

    assert respuesta.status_code == 422


def test_editar_una_cuenta_dejando_el_nombre_vacio_se_rechaza(cliente: TestClient):
    creada = cliente.post("/cuentas", json=LULO).json()

    respuesta = cliente.patch(f"/cuentas/{creada['id']}", json={"nombre": "  "})

    assert respuesta.status_code == 422
    assert cliente.get(f"/cuentas/{creada['id']}").json()["nombre"] == "Lulo Bank"


# --- Sesión y aislamiento entre usuarios ---


@pytest.mark.parametrize(
    ("metodo", "ruta"),
    [
        ("GET", "/cuentas"),
        ("POST", "/cuentas"),
        ("GET", f"/cuentas/{INEXISTENTE}"),
        ("PATCH", f"/cuentas/{INEXISTENTE}"),
        ("DELETE", f"/cuentas/{INEXISTENTE}"),
    ],
)
def test_sin_jwt_la_api_rechaza_cualquier_operacion_sobre_cuentas(
    anonimo: TestClient, metodo: str, ruta: str
):
    respuesta = anonimo.request(metodo, ruta, json=LULO)

    assert respuesta.status_code == 401


def test_otro_usuario_no_ve_mi_cuenta_en_su_lista(cliente: TestClient, cliente_de_otro: TestClient):
    cliente.post("/cuentas", json=LULO)

    respuesta = cliente_de_otro.get("/cuentas")

    assert respuesta.status_code == 200
    assert respuesta.json() == []


def test_otro_usuario_no_puede_leer_mi_cuenta(cliente: TestClient, cliente_de_otro: TestClient):
    mia = cliente.post("/cuentas", json=LULO).json()

    respuesta = cliente_de_otro.get(f"/cuentas/{mia['id']}")

    assert respuesta.status_code == 404


def test_otro_usuario_no_puede_editar_mi_cuenta(cliente: TestClient, cliente_de_otro: TestClient):
    mia = cliente.post("/cuentas", json=LULO).json()

    respuesta = cliente_de_otro.patch(
        f"/cuentas/{mia['id']}", json={"nombre": "Ajena", "saldo_inicial": "0"}
    )

    assert respuesta.status_code == 404
    sin_cambios = cliente.get(f"/cuentas/{mia['id']}").json()
    assert sin_cambios["nombre"] == "Lulo Bank"
    assert sin_cambios["saldo"] == "1500000.00"


def test_otro_usuario_no_puede_eliminar_mi_cuenta(cliente: TestClient, cliente_de_otro: TestClient):
    mia = cliente.post("/cuentas", json=LULO).json()

    respuesta = cliente_de_otro.delete(f"/cuentas/{mia['id']}")

    assert respuesta.status_code == 404
    assert cliente.get(f"/cuentas/{mia['id']}").status_code == 200


# --- Borrado protegido: Movimientos ---


def _registrar_un_gasto_de_20000(cliente: TestClient, cuenta: dict) -> dict:
    categoria = cliente.post("/categorias", json={"nombre": "Comida", "tipo": "gasto"}).json()
    respuesta = cliente.post(
        "/movimientos",
        json={
            "cuenta_id": cuenta["id"],
            "categoria_id": categoria["id"],
            "tipo": "gasto",
            "monto": "20000",
            "fecha": "2026-02-01",
        },
    )
    assert respuesta.status_code == 201, respuesta.text
    return respuesta.json()


def test_eliminar_una_cuenta_que_tiene_movimientos_se_rechaza_y_la_cuenta_sigue_existiendo(
    cliente: TestClient,
):
    lulo = cliente.post("/cuentas", json=LULO).json()
    gasto = _registrar_un_gasto_de_20000(cliente, lulo)

    respuesta = cliente.delete(f"/cuentas/{lulo['id']}")

    assert respuesta.status_code == 409
    assert respuesta.json() == {
        "detail": "No se puede eliminar una cuenta que tiene movimientos o transferencias"
    }
    assert cliente.get(f"/cuentas/{lulo['id']}").json()["saldo"] == "1480000.00"
    assert cliente.get("/movimientos").json() == [gasto]


def test_una_cuenta_se_puede_eliminar_despues_de_eliminar_sus_movimientos(cliente: TestClient):
    lulo = cliente.post("/cuentas", json=LULO).json()
    gasto = _registrar_un_gasto_de_20000(cliente, lulo)
    cliente.delete(f"/movimientos/{gasto['id']}")

    respuesta = cliente.delete(f"/cuentas/{lulo['id']}")

    assert respuesta.status_code == 204
    assert cliente.get("/cuentas").json() == []


# --- Borrado protegido: Transferencias ---


@pytest.mark.parametrize("lado", ["origen", "destino"])
def test_eliminar_una_cuenta_que_es_origen_o_destino_de_una_transferencia_responde_409(
    cliente: TestClient, lado: str
):
    lulo = cliente.post("/cuentas", json=LULO).json()
    efectivo = cliente.post("/cuentas", json=EFECTIVO).json()
    transferencia = cliente.post(
        "/transferencias",
        json={
            "cuenta_origen_id": lulo["id"],
            "cuenta_destino_id": efectivo["id"],
            "monto": "200000",
            "fecha": "2026-03-10",
        },
    ).json()
    cuenta = {"origen": lulo, "destino": efectivo}[lado]

    respuesta = cliente.delete(f"/cuentas/{cuenta['id']}")

    assert respuesta.status_code == 409
    assert respuesta.json() == {
        "detail": "No se puede eliminar una cuenta que tiene movimientos o transferencias"
    }
    assert cliente.get(f"/cuentas/{cuenta['id']}").status_code == 200
    assert cliente.get(f"/transferencias/{transferencia['id']}").status_code == 200


def test_una_cuenta_se_puede_eliminar_despues_de_eliminar_sus_transferencias(cliente: TestClient):
    lulo = cliente.post("/cuentas", json=LULO).json()
    efectivo = cliente.post("/cuentas", json=EFECTIVO).json()
    transferencia = cliente.post(
        "/transferencias",
        json={
            "cuenta_origen_id": lulo["id"],
            "cuenta_destino_id": efectivo["id"],
            "monto": "200000",
            "fecha": "2026-03-10",
        },
    ).json()
    cliente.delete(f"/transferencias/{transferencia['id']}")

    respuesta = cliente.delete(f"/cuentas/{lulo['id']}")

    assert respuesta.status_code == 204
    assert cliente.get(f"/cuentas/{lulo['id']}").status_code == 404


# --- Color ---


def test_crear_una_cuenta_con_color_lo_guarda(cliente: TestClient):
    respuesta = cliente.post("/cuentas", json={**LULO, "color": "malva"})

    assert respuesta.status_code == 201
    assert respuesta.json()["color"] == "malva"
    assert cliente.get("/cuentas").json()[0]["color"] == "malva"


def test_editar_el_color_de_una_cuenta_conserva_lo_demas(cliente: TestClient):
    creada = cliente.post("/cuentas", json=LULO).json()

    respuesta = cliente.patch(f"/cuentas/{creada['id']}", json={"color": "salvia"})

    assert respuesta.status_code == 200
    assert respuesta.json() == {**creada, "color": "salvia"}
    assert cliente.get(f"/cuentas/{creada['id']}").json() == {**creada, "color": "salvia"}


def test_crear_una_cuenta_con_un_color_fuera_de_la_paleta_se_rechaza(cliente: TestClient):
    respuesta = cliente.post("/cuentas", json={**LULO, "color": "rojo"})

    assert respuesta.status_code == 422
    assert [e["msg"] for e in respuesta.json()["detail"]] == ["«color» no es un color de la paleta"]
    assert cliente.get("/cuentas").json() == []


def test_editar_una_cuenta_con_un_color_fuera_de_la_paleta_se_rechaza(cliente: TestClient):
    creada = cliente.post("/cuentas", json=LULO).json()

    respuesta = cliente.patch(f"/cuentas/{creada['id']}", json={"color": "fucsia"})

    assert respuesta.status_code == 422
    assert cliente.get(f"/cuentas/{creada['id']}").json() == creada
