import pytest
from fastapi.testclient import TestClient


def _categoria(cliente: TestClient, nombre: str = "Comida", tipo: str = "gasto") -> str:
    respuesta = cliente.post("/categorias", json={"nombre": nombre, "tipo": tipo})
    assert respuesta.status_code == 201, respuesta.text
    return respuesta.json()["id"]


def _presupuesto(
    cliente: TestClient, categoria_id: str, limite: str = "100000", mes: str = "2026-01-01"
) -> str:
    respuesta = cliente.post(
        "/presupuestos", json={"categoria_id": categoria_id, "limite": limite, "mes": mes}
    )
    assert respuesta.status_code == 201, respuesta.text
    return respuesta.json()["id"]


def test_cambiar_el_limite_en_marzo_conserva_los_de_enero_y_febrero(cliente: TestClient):
    presupuesto = _presupuesto(cliente, _categoria(cliente))

    cambio = cliente.patch(
        f"/presupuestos/{presupuesto}", json={"limite": "200000", "mes": "2026-03-01"}
    )
    assert cambio.status_code == 200, cambio.text

    detalle = cliente.get(f"/presupuestos/{presupuesto}", params={"mes": "2026-04-01"}).json()
    assert [(m["mes"], m["limite"]) for m in detalle["historial"]] == [
        ("2026-03-01", "200000.00"),
        ("2026-02-01", "100000.00"),
        ("2026-01-01", "100000.00"),
    ]


def _cuenta(cliente: TestClient, nombre: str = "Efectivo") -> str:
    respuesta = cliente.post(
        "/cuentas",
        json={
            "nombre": nombre,
            "tipo": "efectivo",
            "saldo_inicial": "0",
            "fecha_saldo_inicial": "2026-01-01",
        },
    )
    assert respuesta.status_code == 201, respuesta.text
    return respuesta.json()["id"]


def _gasto(cliente: TestClient, cuenta: str, categoria: str, monto: str, fecha: str) -> None:
    respuesta = cliente.post(
        "/movimientos",
        json={
            "cuenta_id": cuenta,
            "categoria_id": categoria,
            "tipo": "gasto",
            "monto": monto,
            "fecha": fecha,
        },
    )
    assert respuesta.status_code == 201, respuesta.text


def _del_mes(cliente: TestClient, mes: str = "2026-01-01") -> list[dict]:
    respuesta = cliente.get("/presupuestos", params={"mes": mes})
    assert respuesta.status_code == 200, respuesta.text
    return respuesta.json()


def test_crear_lo_devuelve_sin_gasto(cliente: TestClient):
    categoria = _categoria(cliente)

    respuesta = cliente.post(
        "/presupuestos", json={"categoria_id": categoria, "limite": "100000", "mes": "2026-01-15"}
    )

    assert respuesta.status_code == 201
    assert respuesta.json() == {
        "id": respuesta.json()["id"],
        "categoria_id": categoria,
        "mes": "2026-01-01",
        "limite": "100000.00",
        "gastado": "0.00",
        "porcentaje": 0,
        "estado": "bien",
    }


@pytest.mark.parametrize(
    ("monto", "porcentaje", "estado"),
    [
        ("79999.99", 79, "bien"),
        ("80000", 80, "cerca"),
        ("99999.99", 99, "cerca"),
        ("100000", 100, "excedido"),
        ("150000", 150, "excedido"),
    ],
)
def test_estado_y_porcentaje_del_mes(cliente: TestClient, monto: str, porcentaje: int, estado: str):
    categoria = _categoria(cliente)
    _presupuesto(cliente, categoria)
    # Pasarse del límite no impide registrar: `_gasto` exige 201.
    _gasto(cliente, _cuenta(cliente), categoria, monto, "2026-01-31")

    [leido] = _del_mes(cliente)

    assert (leido["porcentaje"], leido["estado"]) == (porcentaje, estado)


def test_suma_todas_las_cuentas_solo_del_mes_y_ordena_por_cercania(cliente: TestClient):
    comida, ocio = _categoria(cliente), _categoria(cliente, "Ocio")
    efectivo, banco = _cuenta(cliente), _cuenta(cliente, "Banco")
    _presupuesto(cliente, comida)
    _presupuesto(cliente, ocio, "10000")
    _gasto(cliente, efectivo, comida, "20000", "2026-01-01")
    _gasto(cliente, banco, comida, "30000", "2026-01-31")
    _gasto(cliente, banco, comida, "99000", "2026-02-01")
    _gasto(cliente, banco, ocio, "9000", "2026-01-10")

    assert [(p["categoria_id"], p["gastado"]) for p in _del_mes(cliente)] == [
        (ocio, "9000.00"),
        (comida, "50000.00"),
    ]
    assert _del_mes(cliente, "2025-12-01") == []


def test_el_historial_compara_cada_mes_con_su_limite(cliente: TestClient):
    categoria, cuenta = _categoria(cliente), _cuenta(cliente)
    presupuesto = _presupuesto(cliente, categoria)
    _gasto(cliente, cuenta, categoria, "90000", "2026-01-10")
    _gasto(cliente, cuenta, categoria, "50000", "2026-02-10")
    # Editar dos veces el mismo mes reemplaza su límite.
    for limite in ("300000", "40000"):
        cliente.patch(f"/presupuestos/{presupuesto}", json={"limite": limite, "mes": "2026-02-01"})

    detalle = cliente.get(f"/presupuestos/{presupuesto}", params={"mes": "2026-03-01"}).json()

    assert [(m["gastado"], m["limite"], m["estado"]) for m in detalle["historial"]] == [
        ("50000.00", "40000.00", "excedido"),
        ("90000.00", "100000.00", "cerca"),
    ]


def test_rechaza_una_categoria_de_ingreso_con_422(cliente: TestClient):
    categoria = _categoria(cliente, "Salario", "ingreso")

    respuesta = cliente.post(
        "/presupuestos", json={"categoria_id": categoria, "limite": "1", "mes": "2026-01-01"}
    )

    assert respuesta.status_code == 422


def test_rechaza_un_segundo_presupuesto_de_la_misma_categoria_con_409(cliente: TestClient):
    categoria = _categoria(cliente)
    _presupuesto(cliente, categoria)

    respuesta = cliente.post(
        "/presupuestos", json={"categoria_id": categoria, "limite": "1", "mes": "2026-02-01"}
    )

    assert respuesta.status_code == 409


def test_eliminarlo_no_toca_los_movimientos(cliente: TestClient):
    categoria = _categoria(cliente)
    presupuesto = _presupuesto(cliente, categoria)
    _gasto(cliente, _cuenta(cliente), categoria, "5000", "2026-01-10")
    antes = cliente.get("/movimientos").json()

    assert cliente.delete(f"/presupuestos/{presupuesto}").status_code == 204

    assert _del_mes(cliente) == []
    assert cliente.get("/movimientos").json() == antes


def test_el_presupuesto_de_otro_usuario_no_existe(cliente: TestClient, cliente_de_otro: TestClient):
    categoria = _categoria(cliente)
    presupuesto = _presupuesto(cliente, categoria)
    ruta, mes = f"/presupuestos/{presupuesto}", {"mes": "2026-01-01"}

    assert _del_mes(cliente_de_otro) == []
    assert cliente_de_otro.get(ruta, params=mes).status_code == 404
    assert cliente_de_otro.patch(ruta, json={"limite": "1", **mes}).status_code == 404
    assert cliente_de_otro.delete(ruta).status_code == 404
    ajeno = cliente_de_otro.post(
        "/presupuestos", json={"categoria_id": categoria, "limite": "1", **mes}
    )
    assert ajeno.status_code == 422
    assert _del_mes(cliente)[0]["limite"] == "100000.00"


def _alertas(cliente: TestClient, mes: str = "2026-01-01") -> list[tuple[str, str]]:
    respuesta = cliente.get("/presupuestos/alertas", params={"mes": mes})
    assert respuesta.status_code == 200, respuesta.text
    return [(p["id"], p["estado"]) for p in respuesta.json()]


def test_la_alerta_aparece_al_80_y_al_100_y_desaparece_al_dejar_de_cumplirse(
    cliente: TestClient,
):
    cuenta = _cuenta(cliente)
    categoria = _categoria(cliente)
    presupuesto = _presupuesto(cliente, categoria)
    _presupuesto(cliente, _categoria(cliente, "Ocio"))  # Sin gasto: nunca alerta.

    _gasto(cliente, cuenta, categoria, "79999", "2026-01-10")
    assert _alertas(cliente) == []
    _gasto(cliente, cuenta, categoria, "1", "2026-01-10")
    assert _alertas(cliente) == [(presupuesto, "cerca")]
    _gasto(cliente, cuenta, categoria, "20000", "2026-01-11")
    assert _alertas(cliente) == [(presupuesto, "excedido")]
    assert _alertas(cliente, "2026-02-01") == []

    cliente.patch(f"/presupuestos/{presupuesto}", json={"limite": "200000", "mes": "2026-01-01"})
    assert _alertas(cliente) == []


@pytest.mark.parametrize("que", ["movimientos", "presupuestos"])
def test_la_alerta_desaparece_al_eliminar_el_gasto_o_el_presupuesto(cliente: TestClient, que: str):
    categoria = _categoria(cliente)
    presupuesto = _presupuesto(cliente, categoria)
    _gasto(cliente, _cuenta(cliente), categoria, "90000", "2026-01-10")
    assert _alertas(cliente) == [(presupuesto, "cerca")]

    elemento = presupuesto if que == "presupuestos" else cliente.get("/movimientos").json()[0]["id"]
    assert cliente.delete(f"/{que}/{elemento}").status_code == 204

    assert _alertas(cliente) == []


def test_las_alertas_son_de_cada_usuario(cliente: TestClient, cliente_de_otro: TestClient):
    categoria = _categoria(cliente)
    _presupuesto(cliente, categoria)
    _gasto(cliente, _cuenta(cliente), categoria, "100000", "2026-01-10")

    assert _alertas(cliente_de_otro) == []


@pytest.mark.parametrize("mes", ["0001-01-01", "9999-12-01"])
def test_un_mes_fuera_de_rango_responde_422(cliente: TestClient, mes: str):
    categoria = _categoria(cliente)
    _presupuesto(cliente, categoria)

    assert cliente.get("/presupuestos", params={"mes": mes}).status_code == 422
    assert cliente.get("/presupuestos/alertas", params={"mes": mes}).status_code == 422
    cuerpo = {"categoria_id": categoria, "limite": "1", "mes": mes}
    assert cliente.post("/presupuestos", json=cuerpo).status_code == 422
