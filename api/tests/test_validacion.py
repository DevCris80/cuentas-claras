"""Los errores de validación (422) llegan en español: la pantalla los muestra tal cual."""

from fastapi.testclient import TestClient


def _mensajes(respuesta) -> list[str]:
    assert respuesta.status_code == 422, respuesta.text
    return [error["msg"] for error in respuesta.json()["detail"]]


def test_un_campo_obligatorio_que_falta_se_explica_en_espanol(cliente: TestClient):
    respuesta = cliente.post("/cuentas", json={"tipo": "digital"})

    assert _mensajes(respuesta) == ["Falta «nombre»"]


UN_ID = "00000000-0000-4000-8000-000000000000"
CUENTA = {"nombre": "Lulo Bank", "tipo": "digital"}
MOVIMIENTO = {
    "cuenta_id": UN_ID,
    "categoria_id": UN_ID,
    "tipo": "gasto",
    "monto": "20000",
    "fecha": "2026-02-01",
}


def test_un_nombre_vacio_se_explica_en_espanol(cliente: TestClient):
    respuesta = cliente.post("/cuentas", json=CUENTA | {"nombre": "   "})

    assert _mensajes(respuesta) == ["«nombre» no puede estar vacío"]


def test_un_nombre_demasiado_largo_se_explica_en_espanol(cliente: TestClient):
    respuesta = cliente.post("/cuentas", json=CUENTA | {"nombre": "x" * 81})

    assert _mensajes(respuesta) == ["«nombre» no puede tener más de 80 caracteres"]


def test_un_tipo_que_no_existe_se_explica_en_espanol(cliente: TestClient):
    respuesta = cliente.post("/cuentas", json=CUENTA | {"tipo": "banco"})

    assert _mensajes(respuesta) == ["«tipo» debe ser 'digital', 'efectivo' o 'deuda'"]


def test_un_monto_que_no_es_numero_se_explica_con_el_nombre_que_ve_el_usuario(
    cliente: TestClient,
):
    respuesta = cliente.post("/cuentas", json=CUENTA | {"saldo_inicial": "mucho"})

    assert _mensajes(respuesta) == ["«saldo inicial» no es un número válido"]


def test_una_fecha_mal_escrita_se_explica_con_el_nombre_que_ve_el_usuario(cliente: TestClient):
    respuesta = cliente.post("/cuentas", json=CUENTA | {"fecha_saldo_inicial": "ayer"})

    assert _mensajes(respuesta) == ["«fecha de corte» no es una fecha válida"]


def test_un_monto_en_cero_se_explica_en_espanol(cliente: TestClient):
    respuesta = cliente.post("/movimientos", json=MOVIMIENTO | {"monto": "0"})

    assert _mensajes(respuesta) == ["«monto» debe ser mayor que 0"]


def test_un_monto_con_mas_de_dos_decimales_se_explica_en_espanol(cliente: TestClient):
    respuesta = cliente.post("/movimientos", json=MOVIMIENTO | {"monto": "20000.123"})

    assert _mensajes(respuesta) == ["«monto» no puede tener más de 2 decimales"]


def test_un_monto_demasiado_grande_se_explica_en_espanol(cliente: TestClient):
    respuesta = cliente.post("/movimientos", json=MOVIMIENTO | {"monto": "1234567890123"})

    assert _mensajes(respuesta) == ["«monto» es un monto demasiado grande"]


def test_un_identificador_mal_escrito_se_explica_con_el_nombre_que_ve_el_usuario(
    cliente: TestClient,
):
    respuesta = cliente.post("/movimientos", json=MOVIMIENTO | {"cuenta_id": "lulo"})

    assert _mensajes(respuesta) == ["«cuenta» no es un identificador válido"]


def test_un_campo_que_no_se_puede_editar_se_explica_en_espanol(cliente: TestClient):
    respuesta = cliente.patch(f"/cuentas/{UN_ID}", json={"tipo": "efectivo"})

    assert _mensajes(respuesta) == ["«tipo» no se puede cambiar"]


def test_un_parametro_de_consulta_mal_escrito_se_explica_en_espanol(cliente: TestClient):
    respuesta = cliente.get("/reportes/resumen", params={"desde": "enero", "hasta": "2026-01-31"})

    assert _mensajes(respuesta) == ["«desde» no es una fecha válida"]


def test_varios_errores_a_la_vez_llegan_todos(cliente: TestClient):
    respuesta = cliente.post("/cuentas", json={"nombre": "", "tipo": "banco"})

    assert _mensajes(respuesta) == [
        "«nombre» no puede estar vacío",
        "«tipo» debe ser 'digital', 'efectivo' o 'deuda'",
    ]
