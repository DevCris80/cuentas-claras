"""Detalle de una `Cuenta`: sus `Movimiento`s y `Transferencia`s mezclados por fecha."""

from fastapi.testclient import TestClient

LULO = {
    "nombre": "Lulo Bank",
    "tipo": "digital",
    "saldo_inicial": "1500000",
    "fecha_saldo_inicial": "2026-01-01",
}
EFECTIVO = {
    "nombre": "Efectivo",
    "tipo": "efectivo",
    "saldo_inicial": "50000",
    "fecha_saldo_inicial": "2026-01-01",
}
INEXISTENTE = "00000000-0000-4000-8000-000000000000"


def _crear(cliente: TestClient, ruta: str, **datos: str) -> dict:
    respuesta = cliente.post(ruta, json=datos)
    assert respuesta.status_code == 201, respuesta.text
    return respuesta.json()


def _movimiento(cliente: TestClient, cuenta: dict, categoria: dict, **datos: str) -> dict:
    return _crear(
        cliente,
        "/movimientos",
        cuenta_id=cuenta["id"],
        categoria_id=categoria["id"],
        tipo=categoria["tipo"],
        **datos,
    )


def _transferencia(cliente: TestClient, origen: dict, destino: dict, **datos: str) -> dict:
    return _crear(
        cliente,
        "/transferencias",
        cuenta_origen_id=origen["id"],
        cuenta_destino_id=destino["id"],
        **datos,
    )


def test_el_detalle_de_una_cuenta_mezcla_movimientos_y_transferencias_del_mas_reciente_al_mas_viejo(
    cliente: TestClient,
):
    lulo = _crear(cliente, "/cuentas", **LULO)
    efectivo = _crear(cliente, "/cuentas", **EFECTIVO)
    comida = _crear(cliente, "/categorias", nombre="Comida", tipo="gasto")
    salario = _crear(cliente, "/categorias", nombre="Salario", tipo="ingreso")
    almuerzo = _movimiento(
        cliente, lulo, comida, monto="20000", fecha="2026-02-01", descripcion="Almuerzo"
    )
    transferencia = _transferencia(
        cliente, lulo, efectivo, monto="200000", fecha="2026-02-10", descripcion="Cajero"
    )
    pago = _movimiento(cliente, lulo, salario, monto="2000000", fecha="2026-02-28")

    respuesta = cliente.get(f"/cuentas/{lulo['id']}/renglones")

    assert respuesta.status_code == 200
    assert respuesta.json() == [
        {
            "clase": "movimiento",
            "id": pago["id"],
            "fecha": "2026-02-28",
            "descripcion": "",
            "monto": "2000000.00",
            "afecta_saldo": True,
            "categoria_id": salario["id"],
            "otra_cuenta_id": None,
        },
        {
            "clase": "transferencia",
            "id": transferencia["id"],
            "fecha": "2026-02-10",
            "descripcion": "Cajero",
            "monto": "-200000.00",
            "afecta_saldo": True,
            "categoria_id": None,
            "otra_cuenta_id": efectivo["id"],
        },
        {
            "clase": "movimiento",
            "id": almuerzo["id"],
            "fecha": "2026-02-01",
            "descripcion": "Almuerzo",
            "monto": "-20000.00",
            "afecta_saldo": True,
            "categoria_id": comida["id"],
            "otra_cuenta_id": None,
        },
    ]


def test_una_transferencia_recibida_aparece_en_el_detalle_del_destino_con_monto_positivo(
    cliente: TestClient,
):
    lulo = _crear(cliente, "/cuentas", **LULO)
    efectivo = _crear(cliente, "/cuentas", **EFECTIVO)
    transferencia = _transferencia(cliente, lulo, efectivo, monto="200000", fecha="2026-02-10")

    renglones = cliente.get(f"/cuentas/{efectivo['id']}/renglones").json()

    assert renglones == [
        {
            "clase": "transferencia",
            "id": transferencia["id"],
            "fecha": "2026-02-10",
            "descripcion": "",
            "monto": "200000.00",
            "afecta_saldo": True,
            "categoria_id": None,
            "otra_cuenta_id": lulo["id"],
        }
    ]


def test_un_renglon_anterior_a_la_fecha_de_corte_aparece_pero_no_afecta_el_saldo(
    cliente: TestClient,
):
    lulo = _crear(cliente, "/cuentas", **LULO)
    efectivo = _crear(cliente, "/cuentas", **EFECTIVO)
    comida = _crear(cliente, "/categorias", nombre="Comida", tipo="gasto")
    _movimiento(cliente, lulo, comida, monto="50000", fecha="2025-12-31")
    _transferencia(cliente, lulo, efectivo, monto="10000", fecha="2025-12-15")
    _movimiento(cliente, lulo, comida, monto="20000", fecha="2026-01-01")

    renglones = cliente.get(f"/cuentas/{lulo['id']}/renglones").json()

    assert [(r["fecha"], r["monto"], r["afecta_saldo"]) for r in renglones] == [
        ("2026-01-01", "-20000.00", True),
        ("2025-12-31", "-50000.00", False),
        ("2025-12-15", "-10000.00", False),
    ]
    assert cliente.get(f"/cuentas/{lulo['id']}").json()["saldo"] == "1480000.00"


def test_el_detalle_de_una_cuenta_no_incluye_lo_de_mis_otras_cuentas(cliente: TestClient):
    lulo = _crear(cliente, "/cuentas", **LULO)
    efectivo = _crear(cliente, "/cuentas", **EFECTIVO)
    comida = _crear(cliente, "/categorias", nombre="Comida", tipo="gasto")
    _movimiento(cliente, efectivo, comida, monto="8000", fecha="2026-02-01")

    assert cliente.get(f"/cuentas/{lulo['id']}/renglones").json() == []


def test_el_detalle_de_una_cuenta_sin_actividad_esta_vacio(cliente: TestClient):
    lulo = _crear(cliente, "/cuentas", **LULO)

    respuesta = cliente.get(f"/cuentas/{lulo['id']}/renglones")

    assert respuesta.status_code == 200
    assert respuesta.json() == []


def test_el_detalle_de_la_cuenta_de_otro_usuario_es_como_si_no_existiera(
    cliente: TestClient, cliente_de_otro: TestClient
):
    lulo = _crear(cliente, "/cuentas", **LULO)

    assert cliente_de_otro.get(f"/cuentas/{lulo['id']}/renglones").status_code == 404
    assert cliente.get(f"/cuentas/{INEXISTENTE}/renglones").status_code == 404


def test_el_detalle_de_una_cuenta_exige_sesion(anonimo: TestClient):
    assert anonimo.get(f"/cuentas/{INEXISTENTE}/renglones").status_code == 401


def test_la_lista_de_movimientos_no_incluye_transferencias(cliente: TestClient):
    lulo = _crear(cliente, "/cuentas", **LULO)
    efectivo = _crear(cliente, "/cuentas", **EFECTIVO)
    _transferencia(cliente, lulo, efectivo, monto="200000", fecha="2026-02-10")

    assert cliente.get("/movimientos").json() == []
