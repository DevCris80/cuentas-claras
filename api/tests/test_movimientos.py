import pytest
from fastapi.testclient import TestClient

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
        },
        {
            "id": febrero["id"],
            "cuenta_id": lulo["id"],
            "categoria_id": comida["id"],
            "tipo": "gasto",
            "monto": "20000.00",
            "fecha": "2026-02-01",
            "descripcion": "Almuerzo",
        },
        {
            "id": enero["id"],
            "cuenta_id": lulo["id"],
            "categoria_id": comida["id"],
            "tipo": "gasto",
            "monto": "8500.50",
            "fecha": "2026-01-15",
            "descripcion": "",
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
