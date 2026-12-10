import pytest
from fastapi.testclient import TestClient


def _meta(cliente: TestClient, **cambios: object) -> str:
    respuesta = cliente.post(
        "/metas", json={"nombre": "Viaje", "monto_objetivo": "1000000", **cambios}
    )
    assert respuesta.status_code == 201, respuesta.text
    return respuesta.json()["id"]


def _abono(cliente: TestClient, meta: str, monto: str, fecha: str = "2026-01-10") -> str:
    respuesta = cliente.post(f"/metas/{meta}/abonos", json={"monto": monto, "fecha": fecha})
    assert respuesta.status_code == 201, respuesta.text
    return respuesta.json()["id"]


def _leer(cliente: TestClient, meta: str) -> dict:
    respuesta = cliente.get(f"/metas/{meta}")
    assert respuesta.status_code == 200, respuesta.text
    return respuesta.json()


def test_crear_una_meta_la_devuelve_sin_avance(cliente: TestClient):
    respuesta = cliente.post("/metas", json={"nombre": " Viaje ", "monto_objetivo": "1000000"})

    assert respuesta.status_code == 201, respuesta.text
    assert respuesta.json() == {
        "id": respuesta.json()["id"],
        "nombre": "Viaje",
        "monto_objetivo": "1000000.00",
        "fecha_objetivo": None,
        "color": "pizarra",
        "avance": "0.00",
        "porcentaje": 0,
    }


def test_el_avance_suma_abonos_y_resta_retiros(cliente: TestClient):
    meta = _meta(cliente)
    _abono(cliente, meta, "400000", "2026-01-10")
    _abono(cliente, meta, "-150000", "2026-02-10")
    _abono(cliente, meta, "50000.50", "2026-03-10")

    detalle = _leer(cliente, meta)

    assert detalle["avance"] == "300000.50"
    assert detalle["porcentaje"] == 30
    # Del más reciente al más antiguo.
    assert [(a["fecha"], a["monto"]) for a in detalle["abonos"]] == [
        ("2026-03-10", "50000.50"),
        ("2026-02-10", "-150000.00"),
        ("2026-01-10", "400000.00"),
    ]
    assert cliente.get("/metas").json()[0]["avance"] == "300000.50"


def test_el_porcentaje_puede_pasar_de_cien(cliente: TestClient):
    meta = _meta(cliente)
    _abono(cliente, meta, "1500000")

    assert _leer(cliente, meta)["porcentaje"] == 150


def test_no_se_puede_retirar_mas_de_lo_ahorrado(cliente: TestClient):
    meta = _meta(cliente)
    _abono(cliente, meta, "100000")

    respuesta = cliente.post(
        f"/metas/{meta}/abonos", json={"monto": "-100000.01", "fecha": "2026-01-11"}
    )

    assert respuesta.status_code == 422
    assert isinstance(respuesta.json()["detail"], str)
    assert _leer(cliente, meta)["avance"] == "100000.00"


def test_se_puede_retirar_todo_lo_ahorrado(cliente: TestClient):
    meta = _meta(cliente)
    _abono(cliente, meta, "100000")
    _abono(cliente, meta, "-100000")

    assert _leer(cliente, meta)["avance"] == "0.00"


def test_editar_un_abono_no_puede_dejar_el_avance_negativo(cliente: TestClient):
    meta = _meta(cliente)
    abono = _abono(cliente, meta, "100000")
    _abono(cliente, meta, "-80000")

    rechazado = cliente.patch(f"/metas/{meta}/abonos/{abono}", json={"monto": "79999"})
    assert rechazado.status_code == 422
    assert _leer(cliente, meta)["avance"] == "20000.00"

    aceptado = cliente.patch(
        f"/metas/{meta}/abonos/{abono}", json={"monto": "80000", "nota": "corregido"}
    )
    assert aceptado.status_code == 200, aceptado.text
    assert aceptado.json() == {
        "id": abono,
        "monto": "80000.00",
        "fecha": "2026-01-10",
        "nota": "corregido",
    }
    assert _leer(cliente, meta)["avance"] == "0.00"


def test_eliminar_un_abono_no_puede_dejar_el_avance_negativo(cliente: TestClient):
    meta = _meta(cliente)
    abono = _abono(cliente, meta, "100000")
    retiro = _abono(cliente, meta, "-80000")

    assert cliente.delete(f"/metas/{meta}/abonos/{abono}").status_code == 422
    assert _leer(cliente, meta)["avance"] == "20000.00"

    assert cliente.delete(f"/metas/{meta}/abonos/{retiro}").status_code == 204
    assert cliente.delete(f"/metas/{meta}/abonos/{abono}").status_code == 204
    assert _leer(cliente, meta)["abonos"] == []


@pytest.mark.parametrize("monto", ["0", "1.001", "1000000000000"])
def test_un_abono_con_monto_invalido_se_rechaza(cliente: TestClient, monto: str):
    meta = _meta(cliente)

    respuesta = cliente.post(f"/metas/{meta}/abonos", json={"monto": monto, "fecha": "2026-01-10"})

    assert respuesta.status_code == 422


@pytest.mark.parametrize(
    "cambios",
    [{"nombre": "  "}, {"monto_objetivo": "0"}, {"monto_objetivo": "-1"}, {"color": "fucsia"}],
)
def test_una_meta_con_datos_invalidos_se_rechaza(cliente: TestClient, cambios: dict):
    respuesta = cliente.post("/metas", json={"nombre": "Viaje", "monto_objetivo": "1", **cambios})

    assert respuesta.status_code == 422


def test_editar_una_meta_cambia_solo_lo_que_se_manda_y_permite_quitar_la_fecha(
    cliente: TestClient,
):
    meta = _meta(cliente, fecha_objetivo="2026-12-31", color="ocre")
    _abono(cliente, meta, "500000")

    editada = cliente.patch(f"/metas/{meta}", json={"monto_objetivo": "2000000"})
    assert editada.status_code == 200, editada.text
    assert editada.json()["fecha_objetivo"] == "2026-12-31"
    assert editada.json()["color"] == "ocre"
    assert editada.json()["porcentaje"] == 25

    sin_fecha = cliente.patch(f"/metas/{meta}", json={"fecha_objetivo": None})
    assert sin_fecha.status_code == 200, sin_fecha.text
    assert sin_fecha.json()["fecha_objetivo"] is None
    assert sin_fecha.json()["nombre"] == "Viaje"


def test_un_ahorro_sin_objetivo_arranca_con_lo_ya_ahorrado(cliente: TestClient):
    respuesta = cliente.post("/metas", json={"nombre": "Colchón", "ahorrado": "2500000"})

    assert respuesta.status_code == 201, respuesta.text
    creada = respuesta.json()
    assert (creada["monto_objetivo"], creada["avance"], creada["porcentaje"]) == (
        None,
        "2500000.00",
        None,
    )
    assert [a["monto"] for a in _leer(cliente, creada["id"])["abonos"]] == ["2500000.00"]


@pytest.mark.parametrize("ahorrado", ["0", "-1"])
def test_lo_ya_ahorrado_debe_ser_positivo(cliente: TestClient, ahorrado: str):
    respuesta = cliente.post("/metas", json={"nombre": "Colchón", "ahorrado": ahorrado})

    assert respuesta.status_code == 422
    assert cliente.get("/metas").json() == []


def test_una_fecha_objetivo_pide_monto_objetivo(cliente: TestClient):
    sin_monto = cliente.post("/metas", json={"nombre": "x", "fecha_objetivo": "2027-01-01"})
    assert sin_monto.status_code == 422

    meta = _meta(cliente, fecha_objetivo="2027-01-01")
    assert cliente.patch(f"/metas/{meta}", json={"monto_objetivo": None}).status_code == 422
    assert _leer(cliente, meta)["monto_objetivo"] == "1000000.00"

    quitados = cliente.patch(
        f"/metas/{meta}", json={"monto_objetivo": None, "fecha_objetivo": None}
    )
    assert quitados.status_code == 200, quitados.text
    assert (quitados.json()["monto_objetivo"], quitados.json()["porcentaje"]) == (None, None)


@pytest.mark.parametrize("campo", ["nombre", "color"])
def test_editar_una_meta_no_permite_vaciar_un_campo_obligatorio(cliente: TestClient, campo: str):
    meta = _meta(cliente)

    assert cliente.patch(f"/metas/{meta}", json={campo: None}).status_code == 422


@pytest.mark.parametrize("campo", ["monto", "fecha", "nota"])
def test_editar_un_abono_no_permite_nulos(cliente: TestClient, campo: str):
    meta = _meta(cliente)
    abono = _abono(cliente, meta, "1000")

    respuesta = cliente.patch(f"/metas/{meta}/abonos/{abono}", json={campo: None})

    assert respuesta.status_code == 422


def test_eliminar_una_meta_borra_sus_abonos(cliente: TestClient):
    meta = _meta(cliente)
    abono = _abono(cliente, meta, "1000")

    assert cliente.delete(f"/metas/{meta}").status_code == 204

    assert cliente.get(f"/metas/{meta}").status_code == 404
    assert cliente.delete(f"/metas/{meta}/abonos/{abono}").status_code == 404
    assert cliente.get("/metas").json() == []


def test_un_abono_solo_se_toca_desde_su_meta(cliente: TestClient):
    meta, otra = _meta(cliente), _meta(cliente, nombre="Moto")
    abono = _abono(cliente, meta, "1000")

    assert cliente.patch(f"/metas/{otra}/abonos/{abono}", json={"monto": "1"}).status_code == 404
    assert cliente.delete(f"/metas/{otra}/abonos/{abono}").status_code == 404


def test_abonar_y_borrar_metas_no_cambia_saldos_ni_reportes(cliente: TestClient):
    cuenta = cliente.post(
        "/cuentas",
        json={
            "nombre": "Efectivo",
            "tipo": "efectivo",
            "saldo_inicial": "500000",
            "fecha_saldo_inicial": "2026-01-01",
        },
    )
    assert cuenta.status_code == 201, cuenta.text

    def foto() -> list:
        return [
            cliente.get("/cuentas").json(),
            cliente.get("/movimientos").json(),
            cliente.get(
                "/reportes/resumen", params={"desde": "2026-01-01", "hasta": "2026-12-31"}
            ).json(),
        ]

    antes = foto()
    meta = _meta(cliente)
    _abono(cliente, meta, "400000")
    _abono(cliente, meta, "-100000")
    assert foto() == antes

    assert cliente.delete(f"/metas/{meta}").status_code == 204
    assert foto() == antes


def test_otro_usuario_no_ve_ni_toca_mis_metas(cliente: TestClient, cliente_de_otro: TestClient):
    meta = _meta(cliente)
    abono = _abono(cliente, meta, "1000")

    assert cliente_de_otro.get("/metas").json() == []
    intentos = [
        cliente_de_otro.get(f"/metas/{meta}"),
        cliente_de_otro.patch(f"/metas/{meta}", json={"nombre": "Mía"}),
        cliente_de_otro.delete(f"/metas/{meta}"),
        cliente_de_otro.post(f"/metas/{meta}/abonos", json={"monto": "1", "fecha": "2026-01-10"}),
        cliente_de_otro.patch(f"/metas/{meta}/abonos/{abono}", json={"monto": "1"}),
        cliente_de_otro.delete(f"/metas/{meta}/abonos/{abono}"),
    ]
    assert [r.status_code for r in intentos] == [404] * len(intentos)
    assert _leer(cliente, meta)["avance"] == "1000.00"


def test_sin_jwt_se_rechaza(anonimo: TestClient):
    assert anonimo.get("/metas").status_code == 401
    assert anonimo.post("/metas", json={"nombre": "x", "monto_objetivo": "1"}).status_code == 401
