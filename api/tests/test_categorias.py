import pytest
from fastapi.testclient import TestClient


def test_crear_una_categoria_la_devuelve_con_su_nombre_y_tipo(cliente: TestClient):
    respuesta = cliente.post("/categorias", json={"nombre": "Comida", "tipo": "gasto"})

    assert respuesta.status_code == 201
    cuerpo = respuesta.json()
    assert cuerpo == {
        "id": cuerpo["id"],
        "nombre": "Comida",
        "tipo": "gasto",
        "color": "pizarra",
        "icono": "etiqueta",
    }
    assert len(cuerpo["id"]) == 36


def _crear(cliente: TestClient, nombre: str, tipo: str) -> dict:
    respuesta = cliente.post("/categorias", json={"nombre": nombre, "tipo": tipo})
    assert respuesta.status_code == 201, respuesta.text
    return respuesta.json()


def test_listar_devuelve_las_categorias_ordenadas_por_tipo_y_luego_por_nombre(
    cliente: TestClient,
):
    _crear(cliente, "Salario", "ingreso")
    _crear(cliente, "Transporte", "gasto")
    _crear(cliente, "comida", "gasto")
    _crear(cliente, "Aporte de los padres", "ingreso")

    respuesta = cliente.get("/categorias")

    assert respuesta.status_code == 200
    assert [(c["tipo"], c["nombre"]) for c in respuesta.json()] == [
        ("gasto", "comida"),
        ("gasto", "Transporte"),
        ("ingreso", "Aporte de los padres"),
        ("ingreso", "Salario"),
    ]


def test_listar_filtrando_por_tipo_devuelve_solo_las_categorias_de_ese_tipo(
    cliente: TestClient,
):
    _crear(cliente, "Salario", "ingreso")
    _crear(cliente, "Comida", "gasto")
    _crear(cliente, "Aporte de los padres", "ingreso")

    respuesta = cliente.get("/categorias", params={"tipo": "ingreso"})

    assert respuesta.status_code == 200
    assert [(c["tipo"], c["nombre"]) for c in respuesta.json()] == [
        ("ingreso", "Aporte de los padres"),
        ("ingreso", "Salario"),
    ]


def test_listar_filtrando_por_un_tipo_que_no_existe_se_rechaza(cliente: TestClient):
    respuesta = cliente.get("/categorias", params={"tipo": "ahorro"})

    assert respuesta.status_code == 422


def test_renombrar_una_categoria_cambia_su_nombre_y_conserva_su_tipo(cliente: TestClient):
    categoria = _crear(cliente, "Comida", "gasto")

    respuesta = cliente.patch(f"/categorias/{categoria['id']}", json={"nombre": "Mercado"})

    assert respuesta.status_code == 200
    assert respuesta.json() == {
        "id": categoria["id"],
        "nombre": "Mercado",
        "tipo": "gasto",
        "color": "pizarra",
        "icono": "etiqueta",
    }
    assert cliente.get("/categorias").json() == [
        {
            "id": categoria["id"],
            "nombre": "Mercado",
            "tipo": "gasto",
            "color": "pizarra",
            "icono": "etiqueta",
        }
    ]


def test_renombrar_no_permite_cambiar_el_tipo_de_una_categoria(cliente: TestClient):
    categoria = _crear(cliente, "Comida", "gasto")

    respuesta = cliente.patch(
        f"/categorias/{categoria['id']}", json={"nombre": "Comida", "tipo": "ingreso"}
    )

    assert respuesta.status_code == 422
    assert cliente.get("/categorias").json() == [
        {
            "id": categoria["id"],
            "nombre": "Comida",
            "tipo": "gasto",
            "color": "pizarra",
            "icono": "etiqueta",
        }
    ]


def test_renombrar_una_categoria_que_no_existe_responde_404(cliente: TestClient):
    respuesta = cliente.patch(
        "/categorias/00000000-0000-4000-8000-000000000000", json={"nombre": "Mercado"}
    )

    assert respuesta.status_code == 404
    assert respuesta.json() == {"detail": "La categoría no existe"}


def test_eliminar_una_categoria_la_quita_de_la_lista(cliente: TestClient):
    comida = _crear(cliente, "Comida", "gasto")
    transporte = _crear(cliente, "Transporte", "gasto")

    respuesta = cliente.delete(f"/categorias/{comida['id']}")

    assert respuesta.status_code == 204
    assert respuesta.content == b""
    assert cliente.get("/categorias").json() == [
        {
            "id": transporte["id"],
            "nombre": "Transporte",
            "tipo": "gasto",
            "color": "pizarra",
            "icono": "etiqueta",
        }
    ]


def test_eliminar_una_categoria_que_no_existe_responde_404(cliente: TestClient):
    respuesta = cliente.delete("/categorias/00000000-0000-4000-8000-000000000000")

    assert respuesta.status_code == 404
    assert respuesta.json() == {"detail": "La categoría no existe"}


def test_crear_dos_categorias_con_el_mismo_nombre_y_tipo_se_rechaza(cliente: TestClient):
    comida = _crear(cliente, "Comida", "gasto")

    respuesta = cliente.post("/categorias", json={"nombre": "Comida", "tipo": "gasto"})

    assert respuesta.status_code == 409
    assert respuesta.json() == {"detail": "Ya tienes una categoría de gasto llamada «Comida»"}
    assert cliente.get("/categorias").json() == [
        {
            "id": comida["id"],
            "nombre": "Comida",
            "tipo": "gasto",
            "color": "pizarra",
            "icono": "etiqueta",
        }
    ]


def test_el_nombre_duplicado_se_rechaza_aunque_cambien_las_mayusculas(cliente: TestClient):
    _crear(cliente, "Comida", "gasto")

    respuesta = cliente.post("/categorias", json={"nombre": "comida", "tipo": "gasto"})

    assert respuesta.status_code == 409
    assert respuesta.json() == {"detail": "Ya tienes una categoría de gasto llamada «comida»"}


def test_el_nombre_duplicado_se_rechaza_aunque_lleve_espacios_alrededor(cliente: TestClient):
    _crear(cliente, "Comida", "gasto")

    respuesta = cliente.post("/categorias", json={"nombre": "  Comida ", "tipo": "gasto"})

    assert respuesta.status_code == 409


def test_el_mismo_nombre_se_acepta_en_el_otro_tipo(cliente: TestClient):
    _crear(cliente, "Otros", "gasto")

    respuesta = cliente.post("/categorias", json={"nombre": "Otros", "tipo": "ingreso"})

    assert respuesta.status_code == 201
    assert [(c["tipo"], c["nombre"]) for c in cliente.get("/categorias").json()] == [
        ("gasto", "Otros"),
        ("ingreso", "Otros"),
    ]


def test_renombrar_al_nombre_de_otra_categoria_del_mismo_tipo_se_rechaza(cliente: TestClient):
    comida = _crear(cliente, "Comida", "gasto")
    mercado = _crear(cliente, "Mercado", "gasto")

    respuesta = cliente.patch(f"/categorias/{mercado['id']}", json={"nombre": "COMIDA"})

    assert respuesta.status_code == 409
    assert respuesta.json() == {"detail": "Ya tienes una categoría de gasto llamada «COMIDA»"}
    assert cliente.get("/categorias").json() == [
        {
            "id": comida["id"],
            "nombre": "Comida",
            "tipo": "gasto",
            "color": "pizarra",
            "icono": "etiqueta",
        },
        {
            "id": mercado["id"],
            "nombre": "Mercado",
            "tipo": "gasto",
            "color": "pizarra",
            "icono": "etiqueta",
        },
    ]


def test_renombrar_al_nombre_de_una_categoria_del_otro_tipo_se_acepta(cliente: TestClient):
    _crear(cliente, "Otros", "ingreso")
    varios = _crear(cliente, "Varios", "gasto")

    respuesta = cliente.patch(f"/categorias/{varios['id']}", json={"nombre": "Otros"})

    assert respuesta.status_code == 200
    assert respuesta.json() == {
        "id": varios["id"],
        "nombre": "Otros",
        "tipo": "gasto",
        "color": "pizarra",
        "icono": "etiqueta",
    }


def test_renombrar_una_categoria_cambiando_solo_sus_mayusculas_se_acepta(cliente: TestClient):
    categoria = _crear(cliente, "comida", "gasto")

    respuesta = cliente.patch(f"/categorias/{categoria['id']}", json={"nombre": "Comida"})

    assert respuesta.status_code == 200
    assert respuesta.json() == {
        "id": categoria["id"],
        "nombre": "Comida",
        "tipo": "gasto",
        "color": "pizarra",
        "icono": "etiqueta",
    }


def test_el_nombre_se_guarda_sin_los_espacios_de_alrededor(cliente: TestClient):
    respuesta = cliente.post("/categorias", json={"nombre": "  Comida  ", "tipo": "gasto"})

    assert respuesta.status_code == 201
    assert respuesta.json()["nombre"] == "Comida"


@pytest.mark.parametrize(
    "cuerpo",
    [
        pytest.param({"nombre": "", "tipo": "gasto"}, id="nombre vacío"),
        pytest.param({"nombre": "   ", "tipo": "gasto"}, id="nombre solo con espacios"),
        pytest.param({"nombre": "x" * 61, "tipo": "gasto"}, id="nombre de más de 60 caracteres"),
        pytest.param({"tipo": "gasto"}, id="sin nombre"),
        pytest.param({"nombre": "Comida", "tipo": "ahorro"}, id="tipo que no existe"),
        pytest.param({"nombre": "Comida"}, id="sin tipo"),
    ],
)
def test_crear_una_categoria_con_datos_invalidos_se_rechaza(cliente: TestClient, cuerpo: dict):
    respuesta = cliente.post("/categorias", json=cuerpo)

    assert respuesta.status_code == 422
    assert cliente.get("/categorias").json() == []


def test_un_nombre_de_60_caracteres_se_acepta(cliente: TestClient):
    respuesta = cliente.post("/categorias", json={"nombre": "x" * 60, "tipo": "gasto"})

    assert respuesta.status_code == 201


@pytest.mark.parametrize("nombre", ["", "   ", "x" * 61])
def test_renombrar_una_categoria_a_un_nombre_invalido_se_rechaza(cliente: TestClient, nombre: str):
    categoria = _crear(cliente, "Comida", "gasto")

    respuesta = cliente.patch(f"/categorias/{categoria['id']}", json={"nombre": nombre})

    assert respuesta.status_code == 422
    assert cliente.get("/categorias").json() == [
        {
            "id": categoria["id"],
            "nombre": "Comida",
            "tipo": "gasto",
            "color": "pizarra",
            "icono": "etiqueta",
        }
    ]


@pytest.mark.parametrize(
    ("metodo", "ruta", "cuerpo"),
    [
        ("POST", "/categorias", {"nombre": "Comida", "tipo": "gasto"}),
        ("GET", "/categorias", None),
        ("PATCH", "/categorias/00000000-0000-4000-8000-000000000000", {"nombre": "Comida"}),
        ("DELETE", "/categorias/00000000-0000-4000-8000-000000000000", None),
    ],
)
def test_sin_jwt_la_api_rechaza_cualquier_operacion_sobre_categorias(
    anonimo: TestClient, metodo: str, ruta: str, cuerpo: dict | None
):
    respuesta = anonimo.request(metodo, ruta, json=cuerpo)

    assert respuesta.status_code == 401


def test_un_usuario_no_ve_las_categorias_de_otro(cliente: TestClient, cliente_de_otro: TestClient):
    _crear(cliente, "Comida", "gasto")

    respuesta = cliente_de_otro.get("/categorias")

    assert respuesta.status_code == 200
    assert respuesta.json() == []


def test_un_usuario_no_puede_renombrar_la_categoria_de_otro(
    cliente: TestClient, cliente_de_otro: TestClient
):
    categoria = _crear(cliente, "Comida", "gasto")

    respuesta = cliente_de_otro.patch(f"/categorias/{categoria['id']}", json={"nombre": "Ajena"})

    assert respuesta.status_code == 404
    assert respuesta.json() == {"detail": "La categoría no existe"}
    assert cliente.get("/categorias").json() == [
        {
            "id": categoria["id"],
            "nombre": "Comida",
            "tipo": "gasto",
            "color": "pizarra",
            "icono": "etiqueta",
        }
    ]


def test_un_usuario_no_puede_eliminar_la_categoria_de_otro(
    cliente: TestClient, cliente_de_otro: TestClient
):
    categoria = _crear(cliente, "Comida", "gasto")

    respuesta = cliente_de_otro.delete(f"/categorias/{categoria['id']}")

    assert respuesta.status_code == 404
    assert respuesta.json() == {"detail": "La categoría no existe"}
    assert cliente.get("/categorias").json() == [
        {
            "id": categoria["id"],
            "nombre": "Comida",
            "tipo": "gasto",
            "color": "pizarra",
            "icono": "etiqueta",
        }
    ]


def test_dos_usuarios_pueden_tener_cada_uno_una_categoria_con_el_mismo_nombre_y_tipo(
    cliente: TestClient, cliente_de_otro: TestClient
):
    _crear(cliente, "Comida", "gasto")

    respuesta = cliente_de_otro.post("/categorias", json={"nombre": "Comida", "tipo": "gasto"})

    assert respuesta.status_code == 201
    assert [(c["tipo"], c["nombre"]) for c in cliente_de_otro.get("/categorias").json()] == [
        ("gasto", "Comida")
    ]


# --- Borrado protegido: Movimientos ---


def _registrar_un_gasto_de_20000(cliente: TestClient, categoria: dict) -> dict:
    cuenta = cliente.post("/cuentas", json={"nombre": "Billetera", "tipo": "efectivo"}).json()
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


def test_eliminar_una_categoria_que_tiene_movimientos_se_rechaza_y_la_categoria_sigue_existiendo(
    cliente: TestClient,
):
    comida = _crear(cliente, "Comida", "gasto")
    gasto = _registrar_un_gasto_de_20000(cliente, comida)

    respuesta = cliente.delete(f"/categorias/{comida['id']}")

    assert respuesta.status_code == 409
    assert respuesta.json() == {
        "detail": "No se puede eliminar una categoría que tiene movimientos"
    }
    assert cliente.get("/categorias").json() == [
        {
            "id": comida["id"],
            "nombre": "Comida",
            "tipo": "gasto",
            "color": "pizarra",
            "icono": "etiqueta",
        }
    ]
    assert cliente.get("/movimientos").json() == [gasto]


def test_una_categoria_se_puede_eliminar_despues_de_eliminar_sus_movimientos(cliente: TestClient):
    comida = _crear(cliente, "Comida", "gasto")
    gasto = _registrar_un_gasto_de_20000(cliente, comida)
    cliente.delete(f"/movimientos/{gasto['id']}")

    respuesta = cliente.delete(f"/categorias/{comida['id']}")

    assert respuesta.status_code == 204
    assert cliente.get("/categorias").json() == []


# --- Color e ícono ---


def test_crear_una_categoria_con_color_e_icono_los_guarda(cliente: TestClient):
    respuesta = cliente.post(
        "/categorias",
        json={"nombre": "Comida", "tipo": "gasto", "color": "terracota", "icono": "comida"},
    )

    assert respuesta.status_code == 201
    cuerpo = respuesta.json()
    assert (cuerpo["color"], cuerpo["icono"]) == ("terracota", "comida")
    assert cliente.get("/categorias").json() == [cuerpo]


def test_editar_el_color_y_el_icono_de_una_categoria_conserva_su_nombre(cliente: TestClient):
    categoria = _crear(cliente, "Bus", "gasto")

    respuesta = cliente.patch(
        f"/categorias/{categoria['id']}", json={"color": "cielo", "icono": "transporte"}
    )

    assert respuesta.status_code == 200
    esperada = {**categoria, "color": "cielo", "icono": "transporte"}
    assert respuesta.json() == esperada
    assert cliente.get("/categorias").json() == [esperada]


def test_renombrar_una_categoria_conserva_su_color_y_su_icono(cliente: TestClient):
    creada = cliente.post(
        "/categorias",
        json={"nombre": "Comida", "tipo": "gasto", "color": "ocre", "icono": "comida"},
    ).json()

    respuesta = cliente.patch(f"/categorias/{creada['id']}", json={"nombre": "Mercado"})

    assert respuesta.json() == {**creada, "nombre": "Mercado"}


@pytest.mark.parametrize(
    ("cuerpo", "mensaje"),
    [
        pytest.param({"color": "fucsia"}, "«color» no es un color de la paleta", id="color"),
        pytest.param({"color": "#ff00"}, "«color» no es un color de la paleta", id="hex-corto"),
        pytest.param(
            {"icono": "cohete"}, "«ícono» no es uno de los íconos disponibles", id="ícono"
        ),
    ],
)
def test_crear_una_categoria_con_un_color_o_icono_fuera_de_la_lista_se_rechaza(
    cliente: TestClient, cuerpo: dict, mensaje: str
):
    respuesta = cliente.post("/categorias", json={"nombre": "Comida", "tipo": "gasto", **cuerpo})

    assert respuesta.status_code == 422
    assert [e["msg"] for e in respuesta.json()["detail"]] == [mensaje]
    assert cliente.get("/categorias").json() == []


@pytest.mark.parametrize("cuerpo", [{"color": "fucsia"}, {"icono": "cohete"}])
def test_editar_una_categoria_con_un_color_o_icono_fuera_de_la_lista_se_rechaza(
    cliente: TestClient, cuerpo: dict
):
    categoria = _crear(cliente, "Comida", "gasto")

    respuesta = cliente.patch(f"/categorias/{categoria['id']}", json=cuerpo)

    assert respuesta.status_code == 422
    assert cliente.get("/categorias").json() == [categoria]


def test_un_color_propio_en_hex_se_guarda_y_llega_a_los_reportes(cliente: TestClient):
    categoria = cliente.post(
        "/categorias", json={"nombre": "Comida", "tipo": "gasto", "color": "#ff0000"}
    )
    assert categoria.status_code == 201, categoria.text

    assert [c["color"] for c in cliente.get("/categorias").json()] == ["#ff0000"]
