import pytest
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


def _dos_cuentas(cliente: TestClient) -> tuple[str, str]:
    """Crea Lulo Bank (1.500.000) y Efectivo (50.000) y devuelve sus ids."""
    lulo = cliente.post("/cuentas", json=LULO).json()
    efectivo = cliente.post("/cuentas", json=EFECTIVO).json()
    return lulo["id"], efectivo["id"]


def _transferencia_de_200000(origen: str, destino: str, **cambios: str) -> dict[str, str]:
    """El cuerpo de una `Transferencia` de 200.000 del 10 de marzo de 2026."""
    return {
        "cuenta_origen_id": origen,
        "cuenta_destino_id": destino,
        "monto": "200000",
        "fecha": "2026-03-10",
        "descripcion": "Retiro de cajero",
    } | cambios


def _saldo(cliente: TestClient, cuenta_id: str) -> str:
    return cliente.get(f"/cuentas/{cuenta_id}").json()["saldo"]


def test_crear_una_transferencia_devuelve_la_transferencia_creada(cliente: TestClient):
    lulo, efectivo = _dos_cuentas(cliente)

    respuesta = cliente.post("/transferencias", json=_transferencia_de_200000(lulo, efectivo))

    assert respuesta.status_code == 201
    transferencia = respuesta.json()
    assert transferencia == {
        "id": transferencia["id"],
        "cuenta_origen_id": lulo,
        "cuenta_destino_id": efectivo,
        "monto": "200000.00",
        "fecha": "2026-03-10",
        "descripcion": "Retiro de cajero",
    }
    assert transferencia["id"]


def test_una_transferencia_sin_descripcion_queda_con_descripcion_vacia(cliente: TestClient):
    lulo, efectivo = _dos_cuentas(cliente)
    sin_descripcion = {
        "cuenta_origen_id": lulo,
        "cuenta_destino_id": efectivo,
        "monto": "200000",
        "fecha": "2026-03-10",
    }

    respuesta = cliente.post("/transferencias", json=sin_descripcion)

    assert respuesta.status_code == 201
    assert respuesta.json()["descripcion"] == ""


def test_la_descripcion_de_una_transferencia_se_guarda_sin_espacios_alrededor(cliente: TestClient):
    lulo, efectivo = _dos_cuentas(cliente)

    respuesta = cliente.post(
        "/transferencias",
        json=_transferencia_de_200000(lulo, efectivo, descripcion="  Retiro de cajero  "),
    )

    assert respuesta.status_code == 201
    assert respuesta.json()["descripcion"] == "Retiro de cajero"


def test_listar_devuelve_mis_transferencias_de_la_fecha_mas_reciente_a_la_mas_antigua(
    cliente: TestClient,
):
    lulo, efectivo = _dos_cuentas(cliente)
    de_marzo = cliente.post("/transferencias", json=_transferencia_de_200000(lulo, efectivo)).json()
    de_abril = cliente.post(
        "/transferencias",
        json=_transferencia_de_200000(
            efectivo, lulo, monto="30000.50", fecha="2026-04-02", descripcion=""
        ),
    ).json()
    de_febrero = cliente.post(
        "/transferencias",
        json=_transferencia_de_200000(lulo, efectivo, monto="15000", fecha="2026-02-20"),
    ).json()

    respuesta = cliente.get("/transferencias")

    assert respuesta.status_code == 200
    assert respuesta.json() == [
        {
            "id": de_abril["id"],
            "cuenta_origen_id": efectivo,
            "cuenta_destino_id": lulo,
            "monto": "30000.50",
            "fecha": "2026-04-02",
            "descripcion": "",
        },
        {
            "id": de_marzo["id"],
            "cuenta_origen_id": lulo,
            "cuenta_destino_id": efectivo,
            "monto": "200000.00",
            "fecha": "2026-03-10",
            "descripcion": "Retiro de cajero",
        },
        {
            "id": de_febrero["id"],
            "cuenta_origen_id": lulo,
            "cuenta_destino_id": efectivo,
            "monto": "15000.00",
            "fecha": "2026-02-20",
            "descripcion": "Retiro de cajero",
        },
    ]


def test_entre_transferencias_de_la_misma_fecha_va_primero_la_ultima_que_se_registro(
    cliente: TestClient,
):
    lulo, efectivo = _dos_cuentas(cliente)
    primera = cliente.post("/transferencias", json=_transferencia_de_200000(lulo, efectivo)).json()
    segunda = cliente.post("/transferencias", json=_transferencia_de_200000(lulo, efectivo)).json()
    tercera = cliente.post("/transferencias", json=_transferencia_de_200000(lulo, efectivo)).json()

    respuesta = cliente.get("/transferencias")

    assert [t["id"] for t in respuesta.json()] == [tercera["id"], segunda["id"], primera["id"]]


def test_leer_una_transferencia_la_devuelve(cliente: TestClient):
    lulo, efectivo = _dos_cuentas(cliente)
    creada = cliente.post("/transferencias", json=_transferencia_de_200000(lulo, efectivo)).json()

    respuesta = cliente.get(f"/transferencias/{creada['id']}")

    assert respuesta.status_code == 200
    assert respuesta.json() == {
        "id": creada["id"],
        "cuenta_origen_id": lulo,
        "cuenta_destino_id": efectivo,
        "monto": "200000.00",
        "fecha": "2026-03-10",
        "descripcion": "Retiro de cajero",
    }


def test_leer_una_transferencia_que_no_existe_responde_404(cliente: TestClient):
    respuesta = cliente.get(f"/transferencias/{INEXISTENTE}")

    assert respuesta.status_code == 404


@pytest.mark.parametrize(
    ("cambio", "editado"),
    [
        ({"monto": "250000.75"}, {"monto": "250000.75"}),
        ({"fecha": "2026-03-12"}, {"fecha": "2026-03-12"}),
        ({"descripcion": "  Cajero del centro  "}, {"descripcion": "Cajero del centro"}),
        ({"descripcion": ""}, {"descripcion": ""}),
    ],
)
def test_editar_un_campo_de_una_transferencia_conserva_lo_demas(
    cliente: TestClient, cambio: dict[str, str], editado: dict[str, str]
):
    lulo, efectivo = _dos_cuentas(cliente)
    creada = cliente.post("/transferencias", json=_transferencia_de_200000(lulo, efectivo)).json()

    respuesta = cliente.patch(f"/transferencias/{creada['id']}", json=cambio)

    esperada = {
        "id": creada["id"],
        "cuenta_origen_id": lulo,
        "cuenta_destino_id": efectivo,
        "monto": "200000.00",
        "fecha": "2026-03-10",
        "descripcion": "Retiro de cajero",
    } | editado
    assert respuesta.status_code == 200
    assert respuesta.json() == esperada
    assert cliente.get(f"/transferencias/{creada['id']}").json() == esperada


def test_editar_la_cuenta_origen_de_una_transferencia_conserva_lo_demas(cliente: TestClient):
    lulo, efectivo = _dos_cuentas(cliente)
    alcancia = cliente.post("/cuentas", json=EFECTIVO | {"nombre": "Alcancía"}).json()["id"]
    creada = cliente.post("/transferencias", json=_transferencia_de_200000(lulo, efectivo)).json()

    respuesta = cliente.patch(
        f"/transferencias/{creada['id']}", json={"cuenta_origen_id": alcancia}
    )

    assert respuesta.status_code == 200
    assert respuesta.json() == {
        "id": creada["id"],
        "cuenta_origen_id": alcancia,
        "cuenta_destino_id": efectivo,
        "monto": "200000.00",
        "fecha": "2026-03-10",
        "descripcion": "Retiro de cajero",
    }


def test_editar_la_cuenta_destino_de_una_transferencia_conserva_lo_demas(cliente: TestClient):
    lulo, efectivo = _dos_cuentas(cliente)
    alcancia = cliente.post("/cuentas", json=EFECTIVO | {"nombre": "Alcancía"}).json()["id"]
    creada = cliente.post("/transferencias", json=_transferencia_de_200000(lulo, efectivo)).json()

    respuesta = cliente.patch(
        f"/transferencias/{creada['id']}", json={"cuenta_destino_id": alcancia}
    )

    assert respuesta.status_code == 200
    assert respuesta.json() == {
        "id": creada["id"],
        "cuenta_origen_id": lulo,
        "cuenta_destino_id": alcancia,
        "monto": "200000.00",
        "fecha": "2026-03-10",
        "descripcion": "Retiro de cajero",
    }


def test_invertir_el_sentido_de_una_transferencia_en_una_sola_edicion(cliente: TestClient):
    lulo, efectivo = _dos_cuentas(cliente)
    creada = cliente.post("/transferencias", json=_transferencia_de_200000(lulo, efectivo)).json()

    respuesta = cliente.patch(
        f"/transferencias/{creada['id']}",
        json={"cuenta_origen_id": efectivo, "cuenta_destino_id": lulo},
    )

    assert respuesta.status_code == 200
    assert respuesta.json()["cuenta_origen_id"] == efectivo
    assert respuesta.json()["cuenta_destino_id"] == lulo


def test_editar_una_transferencia_con_un_campo_desconocido_se_rechaza(cliente: TestClient):
    lulo, efectivo = _dos_cuentas(cliente)
    creada = cliente.post("/transferencias", json=_transferencia_de_200000(lulo, efectivo)).json()

    respuesta = cliente.patch(f"/transferencias/{creada['id']}", json={"categoria_id": INEXISTENTE})

    assert respuesta.status_code == 422


def test_editar_una_transferencia_que_no_existe_responde_404(cliente: TestClient):
    respuesta = cliente.patch(f"/transferencias/{INEXISTENTE}", json={"monto": "1000"})

    assert respuesta.status_code == 404


def test_eliminar_una_transferencia_la_quita_de_la_lista(cliente: TestClient):
    lulo, efectivo = _dos_cuentas(cliente)
    creada = cliente.post("/transferencias", json=_transferencia_de_200000(lulo, efectivo)).json()

    respuesta = cliente.delete(f"/transferencias/{creada['id']}")

    assert respuesta.status_code == 204
    assert cliente.get("/transferencias").json() == []
    assert cliente.get(f"/transferencias/{creada['id']}").status_code == 404


def test_eliminar_una_transferencia_que_no_existe_responde_404(cliente: TestClient):
    respuesta = cliente.delete(f"/transferencias/{INEXISTENTE}")

    assert respuesta.status_code == 404


# --- Saldo de las Cuentas ---


def test_una_transferencia_de_200000_de_lulo_bank_a_efectivo_baja_un_saldo_y_sube_el_otro(
    cliente: TestClient,
):
    lulo, efectivo = _dos_cuentas(cliente)

    cliente.post("/transferencias", json=_transferencia_de_200000(lulo, efectivo))

    assert _saldo(cliente, lulo) == "1300000.00"
    assert _saldo(cliente, efectivo) == "250000.00"


def test_la_lista_de_cuentas_muestra_los_saldos_despues_de_varias_transferencias(
    cliente: TestClient,
):
    lulo, efectivo = _dos_cuentas(cliente)
    cliente.post("/transferencias", json=_transferencia_de_200000(lulo, efectivo))
    cliente.post(
        "/transferencias", json=_transferencia_de_200000(lulo, efectivo, monto="100000.50")
    )
    cliente.post("/transferencias", json=_transferencia_de_200000(efectivo, lulo, monto="20000"))

    cuentas = cliente.get("/cuentas").json()

    assert [(c["nombre"], c["saldo"]) for c in cuentas] == [
        ("Lulo Bank", "1219999.50"),
        ("Efectivo", "330000.50"),
    ]


def test_editar_el_monto_de_una_transferencia_se_refleja_en_ambos_saldos(cliente: TestClient):
    lulo, efectivo = _dos_cuentas(cliente)
    creada = cliente.post("/transferencias", json=_transferencia_de_200000(lulo, efectivo)).json()

    cliente.patch(f"/transferencias/{creada['id']}", json={"monto": "500000"})

    assert _saldo(cliente, lulo) == "1000000.00"
    assert _saldo(cliente, efectivo) == "550000.00"


def test_cambiar_la_cuenta_destino_de_una_transferencia_mueve_el_dinero_a_la_nueva(
    cliente: TestClient,
):
    lulo, efectivo = _dos_cuentas(cliente)
    alcancia = cliente.post("/cuentas", json=EFECTIVO | {"nombre": "Alcancía"}).json()["id"]
    creada = cliente.post("/transferencias", json=_transferencia_de_200000(lulo, efectivo)).json()

    cliente.patch(f"/transferencias/{creada['id']}", json={"cuenta_destino_id": alcancia})

    assert _saldo(cliente, lulo) == "1300000.00"
    assert _saldo(cliente, efectivo) == "50000.00"
    assert _saldo(cliente, alcancia) == "250000.00"


def test_eliminar_una_transferencia_devuelve_ambos_saldos_a_como_estaban(cliente: TestClient):
    lulo, efectivo = _dos_cuentas(cliente)
    creada = cliente.post("/transferencias", json=_transferencia_de_200000(lulo, efectivo)).json()

    cliente.delete(f"/transferencias/{creada['id']}")

    assert _saldo(cliente, lulo) == "1500000.00"
    assert _saldo(cliente, efectivo) == "50000.00"


def test_una_transferencia_con_la_misma_fecha_que_la_fecha_de_corte_cambia_el_saldo(
    cliente: TestClient,
):
    lulo, efectivo = _dos_cuentas(cliente)

    cliente.post(
        "/transferencias", json=_transferencia_de_200000(lulo, efectivo, fecha="2026-01-01")
    )

    assert _saldo(cliente, lulo) == "1300000.00"
    assert _saldo(cliente, efectivo) == "250000.00"


def test_una_transferencia_anterior_a_la_fecha_de_corte_de_ambas_cuentas_no_cambia_ningun_saldo(
    cliente: TestClient,
):
    lulo, efectivo = _dos_cuentas(cliente)

    respuesta = cliente.post(
        "/transferencias", json=_transferencia_de_200000(lulo, efectivo, fecha="2025-12-31")
    )

    assert respuesta.status_code == 201
    assert _saldo(cliente, lulo) == "1500000.00"
    assert _saldo(cliente, efectivo) == "50000.00"


def test_una_transferencia_anterior_solo_al_corte_del_origen_cambia_solo_el_saldo_del_destino(
    cliente: TestClient,
):
    lulo = cliente.post("/cuentas", json=LULO | {"fecha_saldo_inicial": "2026-03-01"}).json()["id"]
    efectivo = cliente.post("/cuentas", json=EFECTIVO).json()["id"]

    cliente.post(
        "/transferencias", json=_transferencia_de_200000(lulo, efectivo, fecha="2026-02-10")
    )

    assert _saldo(cliente, lulo) == "1500000.00"
    assert _saldo(cliente, efectivo) == "250000.00"


def test_una_transferencia_anterior_solo_al_corte_del_destino_cambia_solo_el_saldo_del_origen(
    cliente: TestClient,
):
    lulo = cliente.post("/cuentas", json=LULO).json()["id"]
    efectivo = cliente.post(
        "/cuentas", json=EFECTIVO | {"fecha_saldo_inicial": "2026-03-01"}
    ).json()["id"]

    cliente.post(
        "/transferencias", json=_transferencia_de_200000(lulo, efectivo, fecha="2026-02-10")
    )

    assert _saldo(cliente, lulo) == "1300000.00"
    assert _saldo(cliente, efectivo) == "50000.00"


def test_mover_la_fecha_de_una_transferencia_antes_de_la_fecha_de_corte_la_saca_del_saldo(
    cliente: TestClient,
):
    lulo, efectivo = _dos_cuentas(cliente)
    creada = cliente.post("/transferencias", json=_transferencia_de_200000(lulo, efectivo)).json()

    cliente.patch(f"/transferencias/{creada['id']}", json={"fecha": "2025-12-31"})

    assert _saldo(cliente, lulo) == "1500000.00"
    assert _saldo(cliente, efectivo) == "50000.00"


# --- Validación ---


def test_crear_una_transferencia_con_la_misma_cuenta_en_origen_y_destino_se_rechaza(
    cliente: TestClient,
):
    lulo, _ = _dos_cuentas(cliente)

    respuesta = cliente.post("/transferencias", json=_transferencia_de_200000(lulo, lulo))

    assert respuesta.status_code == 422
    assert respuesta.json() == {
        "detail": "La cuenta origen y la cuenta destino deben ser distintas"
    }
    assert cliente.get("/transferencias").json() == []


@pytest.mark.parametrize("lado", ["cuenta_origen_id", "cuenta_destino_id"])
def test_editar_una_transferencia_dejando_la_misma_cuenta_en_origen_y_destino_se_rechaza(
    cliente: TestClient, lado: str
):
    lulo, efectivo = _dos_cuentas(cliente)
    creada = cliente.post("/transferencias", json=_transferencia_de_200000(lulo, efectivo)).json()
    la_otra = {"cuenta_origen_id": efectivo, "cuenta_destino_id": lulo}[lado]

    respuesta = cliente.patch(f"/transferencias/{creada['id']}", json={lado: la_otra})

    assert respuesta.status_code == 422
    assert respuesta.json() == {
        "detail": "La cuenta origen y la cuenta destino deben ser distintas"
    }
    sin_cambios = cliente.get(f"/transferencias/{creada['id']}").json()
    assert sin_cambios["cuenta_origen_id"] == lulo
    assert sin_cambios["cuenta_destino_id"] == efectivo


@pytest.mark.parametrize("monto", ["0", "0.00", "-200000", "-0.01"])
def test_crear_una_transferencia_con_monto_cero_o_negativo_se_rechaza(
    cliente: TestClient, monto: str
):
    lulo, efectivo = _dos_cuentas(cliente)

    respuesta = cliente.post(
        "/transferencias", json=_transferencia_de_200000(lulo, efectivo, monto=monto)
    )

    assert respuesta.status_code == 422
    assert cliente.get("/transferencias").json() == []
    assert _saldo(cliente, lulo) == "1500000.00"


@pytest.mark.parametrize("monto", ["0", "-200000"])
def test_editar_una_transferencia_dejando_el_monto_en_cero_o_negativo_se_rechaza(
    cliente: TestClient, monto: str
):
    lulo, efectivo = _dos_cuentas(cliente)
    creada = cliente.post("/transferencias", json=_transferencia_de_200000(lulo, efectivo)).json()

    respuesta = cliente.patch(f"/transferencias/{creada['id']}", json={"monto": monto})

    assert respuesta.status_code == 422
    assert cliente.get(f"/transferencias/{creada['id']}").json()["monto"] == "200000.00"


@pytest.mark.parametrize("monto", ["100.123", "1000000000000.00", "mucho"])
def test_crear_una_transferencia_con_un_monto_que_no_es_un_monto_valido_se_rechaza(
    cliente: TestClient, monto: str
):
    lulo, efectivo = _dos_cuentas(cliente)

    respuesta = cliente.post(
        "/transferencias", json=_transferencia_de_200000(lulo, efectivo, monto=monto)
    )

    assert respuesta.status_code == 422


def test_crear_una_transferencia_con_una_descripcion_demasiado_larga_se_rechaza(
    cliente: TestClient,
):
    lulo, efectivo = _dos_cuentas(cliente)

    respuesta = cliente.post(
        "/transferencias", json=_transferencia_de_200000(lulo, efectivo, descripcion="x" * 201)
    )

    assert respuesta.status_code == 422


@pytest.mark.parametrize("campo", ["cuenta_origen_id", "cuenta_destino_id", "monto", "fecha"])
def test_crear_una_transferencia_sin_un_campo_obligatorio_se_rechaza(
    cliente: TestClient, campo: str
):
    lulo, efectivo = _dos_cuentas(cliente)
    incompleta = _transferencia_de_200000(lulo, efectivo)
    del incompleta[campo]

    respuesta = cliente.post("/transferencias", json=incompleta)

    assert respuesta.status_code == 422


@pytest.mark.parametrize(
    ("lado", "detalle"),
    [
        ("cuenta_origen_id", "La cuenta origen no existe"),
        ("cuenta_destino_id", "La cuenta destino no existe"),
    ],
)
def test_crear_una_transferencia_con_una_cuenta_que_no_existe_se_rechaza(
    cliente: TestClient, lado: str, detalle: str
):
    lulo, efectivo = _dos_cuentas(cliente)

    respuesta = cliente.post(
        "/transferencias", json=_transferencia_de_200000(lulo, efectivo) | {lado: INEXISTENTE}
    )

    assert respuesta.status_code == 422
    assert respuesta.json() == {"detail": detalle}
    assert cliente.get("/transferencias").json() == []


@pytest.mark.parametrize(
    ("lado", "detalle"),
    [
        ("cuenta_origen_id", "La cuenta origen no existe"),
        ("cuenta_destino_id", "La cuenta destino no existe"),
    ],
)
def test_editar_una_transferencia_hacia_una_cuenta_que_no_existe_se_rechaza(
    cliente: TestClient, lado: str, detalle: str
):
    lulo, efectivo = _dos_cuentas(cliente)
    creada = cliente.post("/transferencias", json=_transferencia_de_200000(lulo, efectivo)).json()

    respuesta = cliente.patch(f"/transferencias/{creada['id']}", json={lado: INEXISTENTE})

    assert respuesta.status_code == 422
    assert respuesta.json() == {"detail": detalle}
    sin_cambios = cliente.get(f"/transferencias/{creada['id']}").json()
    assert sin_cambios["cuenta_origen_id"] == lulo
    assert sin_cambios["cuenta_destino_id"] == efectivo


# --- Sesión y aislamiento entre usuarios ---


@pytest.mark.parametrize(
    ("metodo", "ruta"),
    [
        ("GET", "/transferencias"),
        ("POST", "/transferencias"),
        ("GET", f"/transferencias/{INEXISTENTE}"),
        ("PATCH", f"/transferencias/{INEXISTENTE}"),
        ("DELETE", f"/transferencias/{INEXISTENTE}"),
    ],
)
def test_sin_jwt_la_api_rechaza_cualquier_operacion_sobre_transferencias(
    anonimo: TestClient, metodo: str, ruta: str
):
    respuesta = anonimo.request(
        metodo, ruta, json=_transferencia_de_200000(INEXISTENTE, INEXISTENTE)
    )

    assert respuesta.status_code == 401


@pytest.mark.parametrize(
    ("lado", "detalle"),
    [
        ("cuenta_origen_id", "La cuenta origen no existe"),
        ("cuenta_destino_id", "La cuenta destino no existe"),
    ],
)
def test_crear_una_transferencia_con_la_cuenta_de_otro_usuario_se_rechaza(
    cliente: TestClient, cliente_de_otro: TestClient, lado: str, detalle: str
):
    lulo, efectivo = _dos_cuentas(cliente)
    ajena = cliente_de_otro.post("/cuentas", json=LULO | {"nombre": "Ajena"}).json()["id"]

    respuesta = cliente.post(
        "/transferencias", json=_transferencia_de_200000(lulo, efectivo) | {lado: ajena}
    )

    assert respuesta.status_code == 422
    assert respuesta.json() == {"detail": detalle}
    assert cliente.get("/transferencias").json() == []
    assert _saldo(cliente_de_otro, ajena) == "1500000.00"


@pytest.mark.parametrize(
    ("lado", "detalle"),
    [
        ("cuenta_origen_id", "La cuenta origen no existe"),
        ("cuenta_destino_id", "La cuenta destino no existe"),
    ],
)
def test_editar_una_transferencia_hacia_la_cuenta_de_otro_usuario_se_rechaza(
    cliente: TestClient, cliente_de_otro: TestClient, lado: str, detalle: str
):
    lulo, efectivo = _dos_cuentas(cliente)
    ajena = cliente_de_otro.post("/cuentas", json=LULO | {"nombre": "Ajena"}).json()["id"]
    creada = cliente.post("/transferencias", json=_transferencia_de_200000(lulo, efectivo)).json()

    respuesta = cliente.patch(f"/transferencias/{creada['id']}", json={lado: ajena})

    assert respuesta.status_code == 422
    assert respuesta.json() == {"detail": detalle}
    assert _saldo(cliente_de_otro, ajena) == "1500000.00"
    assert _saldo(cliente, lulo) == "1300000.00"
    assert _saldo(cliente, efectivo) == "250000.00"


def test_otro_usuario_no_ve_mi_transferencia_en_su_lista(
    cliente: TestClient, cliente_de_otro: TestClient
):
    lulo, efectivo = _dos_cuentas(cliente)
    cliente.post("/transferencias", json=_transferencia_de_200000(lulo, efectivo))

    respuesta = cliente_de_otro.get("/transferencias")

    assert respuesta.status_code == 200
    assert respuesta.json() == []


def test_otro_usuario_no_puede_leer_mi_transferencia(
    cliente: TestClient, cliente_de_otro: TestClient
):
    lulo, efectivo = _dos_cuentas(cliente)
    mia = cliente.post("/transferencias", json=_transferencia_de_200000(lulo, efectivo)).json()

    respuesta = cliente_de_otro.get(f"/transferencias/{mia['id']}")

    assert respuesta.status_code == 404


def test_otro_usuario_no_puede_editar_mi_transferencia(
    cliente: TestClient, cliente_de_otro: TestClient
):
    lulo, efectivo = _dos_cuentas(cliente)
    mia = cliente.post("/transferencias", json=_transferencia_de_200000(lulo, efectivo)).json()

    respuesta = cliente_de_otro.patch(f"/transferencias/{mia['id']}", json={"monto": "1"})

    assert respuesta.status_code == 404
    assert cliente.get(f"/transferencias/{mia['id']}").json()["monto"] == "200000.00"
    assert _saldo(cliente, lulo) == "1300000.00"


def test_otro_usuario_no_puede_eliminar_mi_transferencia(
    cliente: TestClient, cliente_de_otro: TestClient
):
    lulo, efectivo = _dos_cuentas(cliente)
    mia = cliente.post("/transferencias", json=_transferencia_de_200000(lulo, efectivo)).json()

    respuesta = cliente_de_otro.delete(f"/transferencias/{mia['id']}")

    assert respuesta.status_code == 404
    assert cliente.get(f"/transferencias/{mia['id']}").status_code == 200
    assert _saldo(cliente, lulo) == "1300000.00"
