from datetime import date

import pytest
from fastapi.testclient import TestClient


def _categoria(cliente: TestClient, nombre: str = "Comida", tipo: str = "gasto") -> str:
    respuesta = cliente.post("/categorias", json={"nombre": nombre, "tipo": tipo})
    assert respuesta.status_code == 201, respuesta.text
    return respuesta.json()["id"]


def _cuenta(cliente: TestClient, nombre: str = "Efectivo") -> str:
    respuesta = cliente.post(
        "/cuentas",
        json={
            "nombre": nombre,
            "tipo": "efectivo",
            "saldo_inicial": "500000",
            "fecha_saldo_inicial": "2026-01-01",
        },
    )
    assert respuesta.status_code == 201, respuesta.text
    return respuesta.json()["id"]


def _bolsillo(cliente: TestClient, categoria: str, **cambios: object) -> dict:
    respuesta = cliente.post(
        "/bolsillos",
        json={
            "nombre": "Comida de mis papás",
            "categoria_id": categoria,
            "fecha_inicio": "2026-03-01",
            **cambios,
        },
    )
    assert respuesta.status_code == 201, respuesta.text
    return respuesta.json()


def _recargar(cliente: TestClient, bolsillo: str, monto: str) -> dict:
    respuesta = cliente.post(
        f"/bolsillos/{bolsillo}/recargas", json={"monto": monto, "fecha": "2026-03-05"}
    )
    assert respuesta.status_code == 201, respuesta.text
    return respuesta.json()


def _cerrar(cliente: TestClient, bolsillo: str, **cuerpo: object) -> dict:
    respuesta = cliente.post(f"/bolsillos/{bolsillo}/cierres", json=cuerpo)
    assert respuesta.status_code == 201, respuesta.text
    return respuesta.json()


def _leer(cliente: TestClient, bolsillo: str) -> dict:
    respuesta = cliente.get(f"/bolsillos/{bolsillo}")
    assert respuesta.status_code == 200, respuesta.text
    return respuesta.json()


def test_crear_con_recarga_inicial_abre_el_primer_ciclo(cliente: TestClient):
    categoria, cuenta = _categoria(cliente), _cuenta(cliente)

    bolsillo = _bolsillo(cliente, categoria, cuenta_ids=[cuenta], recarga_inicial="200000")

    assert bolsillo == {
        "id": bolsillo["id"],
        "nombre": "Comida de mis papás",
        "categoria_id": categoria,
        "color": "pizarra",
        "cuenta_ids": [cuenta],
        "ciclo": {
            "fecha_inicio": "2026-03-01",
            "fecha_cierre": None,
            "arrastre": "0.00",
            "recargado": "200000.00",
            "cupo": "200000.00",
            "consumido": "0.00",
            "disponible": "200000.00",
            "porcentaje": 0,
            "estado": "bien",
        },
    }
    assert cliente.get("/bolsillos").json() == [bolsillo]
    detalle = _leer(cliente, bolsillo["id"])
    assert [r["monto"] for r in detalle.pop("recargas")] == ["200000.00"]
    assert detalle == {**bolsillo, "historial": []}


def test_sin_recarga_inicial_el_ciclo_empieza_sin_cupo(cliente: TestClient):
    ciclo = _bolsillo(cliente, _categoria(cliente))["ciclo"]

    assert (ciclo["cupo"], ciclo["estado"]) == ("0.00", "agotado")


def test_varios_bolsillos_en_una_categoria_que_ya_tiene_presupuesto(cliente: TestClient):
    categoria = _categoria(cliente)
    presupuesto = cliente.post(
        "/presupuestos", json={"categoria_id": categoria, "limite": "300000", "mes": "2026-03-01"}
    )
    assert presupuesto.status_code == 201, presupuesto.text

    _bolsillo(cliente, categoria)
    _bolsillo(cliente, categoria, nombre="Comida propia")

    assert [b["nombre"] for b in cliente.get("/bolsillos").json()] == [
        "Comida de mis papás",
        "Comida propia",
    ]


def test_una_categoria_de_ingreso_no_puede_tener_bolsillo(cliente: TestClient):
    respuesta = cliente.post(
        "/bolsillos",
        json={"nombre": "x", "categoria_id": _categoria(cliente, "Sueldo", "ingreso")},
    )

    assert respuesta.status_code == 422
    assert cliente.get("/bolsillos").json() == []


def test_no_se_usan_categorias_ni_cuentas_ajenas(cliente: TestClient, cliente_de_otro: TestClient):
    categoria = _categoria(cliente)
    cuenta_ajena = _cuenta(cliente_de_otro)
    categoria_ajena = _categoria(cliente_de_otro)

    for cambios in ({"cuenta_ids": [cuenta_ajena]}, {"categoria_id": categoria_ajena}):
        respuesta = cliente.post(
            "/bolsillos", json={"nombre": "x", "categoria_id": categoria, **cambios}
        )
        assert respuesta.status_code == 422, cambios
    assert cliente.get("/bolsillos").json() == []

    bolsillo = _bolsillo(cliente, categoria)["id"]
    editado = cliente.patch(f"/bolsillos/{bolsillo}", json={"cuenta_ids": [cuenta_ajena]})
    assert editado.status_code == 422


def test_las_recargas_se_acumulan_en_el_ciclo_actual(cliente: TestClient):
    bolsillo = _bolsillo(cliente, _categoria(cliente), recarga_inicial="100000")["id"]

    _recargar(cliente, bolsillo, "50000")
    ciclo = _recargar(cliente, bolsillo, "20000.50")["ciclo"]

    assert ciclo["cupo"] == "170000.50"
    assert ciclo["fecha_inicio"] == "2026-03-01"
    assert _leer(cliente, bolsillo)["historial"] == []


@pytest.mark.parametrize("monto", ["0", "-1", "1.001"])
def test_una_recarga_con_monto_invalido_se_rechaza(cliente: TestClient, monto: str):
    bolsillo = _bolsillo(cliente, _categoria(cliente))["id"]

    respuesta = cliente.post(f"/bolsillos/{bolsillo}/recargas", json={"monto": monto})

    assert respuesta.status_code == 422


def test_cerrar_sin_arrastre_empieza_de_cero_al_dia_siguiente(cliente: TestClient):
    bolsillo = _bolsillo(cliente, _categoria(cliente), recarga_inicial="100000")["id"]

    nuevo = _cerrar(cliente, bolsillo, fecha_cierre="2026-03-31")["ciclo"]

    assert (nuevo["fecha_inicio"], nuevo["fecha_cierre"]) == ("2026-04-01", None)
    assert (nuevo["arrastre"], nuevo["cupo"]) == ("0.00", "0.00")
    [cerrado] = _leer(cliente, bolsillo)["historial"]
    assert (cerrado["fecha_inicio"], cerrado["fecha_cierre"]) == ("2026-03-01", "2026-03-31")
    assert cerrado["cupo"] == "100000.00"


def test_cerrar_con_arrastre_pasa_el_disponible_y_las_recargas_siguientes_se_suman(
    cliente: TestClient,
):
    bolsillo = _bolsillo(cliente, _categoria(cliente), recarga_inicial="100000")["id"]

    _cerrar(cliente, bolsillo, fecha_cierre="2026-03-31", arrastrar=True)
    ciclo = _recargar(cliente, bolsillo, "30000")["ciclo"]
    assert (ciclo["arrastre"], ciclo["recargado"], ciclo["cupo"]) == (
        "100000.00",
        "30000.00",
        "130000.00",
    )

    _cerrar(cliente, bolsillo, fecha_cierre="2026-04-30", arrastrar=True)
    detalle = _leer(cliente, bolsillo)

    assert detalle["ciclo"]["arrastre"] == "130000.00"
    # Del más reciente al más antiguo; cada uno con lo suyo.
    assert [(c["fecha_cierre"], c["cupo"]) for c in detalle["historial"]] == [
        ("2026-04-30", "130000.00"),
        ("2026-03-31", "100000.00"),
    ]


def test_no_se_puede_cerrar_antes_de_que_empiece_el_ciclo(cliente: TestClient):
    bolsillo = _bolsillo(cliente, _categoria(cliente))["id"]

    respuesta = cliente.post(f"/bolsillos/{bolsillo}/cierres", json={"fecha_cierre": "2026-02-28"})

    assert respuesta.status_code == 422
    assert _leer(cliente, bolsillo)["historial"] == []


def test_sin_fechas_se_usa_hoy(cliente: TestClient):
    respuesta = cliente.post(
        "/bolsillos", json={"nombre": "x", "categoria_id": _categoria(cliente)}
    )
    inicio = respuesta.json()["ciclo"]["fecha_inicio"]

    _cerrar(cliente, respuesta.json()["id"])

    [cerrado] = _leer(cliente, respuesta.json()["id"])["historial"]
    assert cerrado["fecha_cierre"] == inicio == date.today().isoformat()


def test_editar_cambia_solo_lo_que_se_manda(cliente: TestClient):
    efectivo, banco = _cuenta(cliente), _cuenta(cliente, "Banco")
    categoria = _categoria(cliente)
    bolsillo = _bolsillo(cliente, categoria, cuenta_ids=[efectivo])["id"]

    editado = cliente.patch(f"/bolsillos/{bolsillo}", json={"nombre": "Mercado"})
    assert editado.status_code == 200, editado.text
    assert (editado.json()["nombre"], editado.json()["cuenta_ids"]) == ("Mercado", [efectivo])

    cambiadas = cliente.patch(f"/bolsillos/{bolsillo}", json={"cuenta_ids": [banco, banco]})
    assert cambiadas.json()["cuenta_ids"] == [banco]
    assert (
        cliente.patch(f"/bolsillos/{bolsillo}", json={"cuenta_ids": []}).json()["cuenta_ids"] == []
    )
    for cuerpo in ({"categoria_id": categoria}, {"nombre": None}, {"nombre": " "}):
        assert cliente.patch(f"/bolsillos/{bolsillo}", json=cuerpo).status_code == 422, cuerpo


def test_eliminar_un_bolsillo_no_toca_movimientos_ni_saldos(cliente: TestClient):
    categoria, cuenta = _categoria(cliente), _cuenta(cliente)
    gasto = cliente.post(
        "/movimientos",
        json={
            "cuenta_id": cuenta,
            "categoria_id": categoria,
            "tipo": "gasto",
            "monto": "15000",
            "fecha": "2026-03-02",
        },
    )
    assert gasto.status_code == 201, gasto.text

    def foto() -> list:
        return [cliente.get("/cuentas").json(), cliente.get("/movimientos").json()]

    antes = foto()
    bolsillo = _bolsillo(cliente, categoria, cuenta_ids=[cuenta], recarga_inicial="1000")["id"]
    _cerrar(cliente, bolsillo, fecha_cierre="2026-03-31", arrastrar=True)
    _recargar(cliente, bolsillo, "500")
    assert foto() == antes

    assert cliente.delete(f"/bolsillos/{bolsillo}").status_code == 204

    assert cliente.get(f"/bolsillos/{bolsillo}").status_code == 404
    assert cliente.get("/bolsillos").json() == []
    assert foto() == antes


def test_eliminar_una_cuenta_sugerida_la_quita_del_bolsillo(cliente: TestClient):
    cuenta = _cuenta(cliente)
    bolsillo = _bolsillo(cliente, _categoria(cliente), cuenta_ids=[cuenta])["id"]

    assert cliente.delete(f"/cuentas/{cuenta}").status_code == 204

    assert _leer(cliente, bolsillo)["cuenta_ids"] == []


def test_otro_usuario_no_ve_ni_toca_mis_bolsillos(cliente: TestClient, cliente_de_otro: TestClient):
    bolsillo = _bolsillo(cliente, _categoria(cliente), recarga_inicial="1000")["id"]

    assert cliente_de_otro.get("/bolsillos").json() == []
    intentos = [
        cliente_de_otro.get(f"/bolsillos/{bolsillo}"),
        cliente_de_otro.patch(f"/bolsillos/{bolsillo}", json={"nombre": "Mío"}),
        cliente_de_otro.delete(f"/bolsillos/{bolsillo}"),
        cliente_de_otro.post(f"/bolsillos/{bolsillo}/recargas", json={"monto": "1"}),
        cliente_de_otro.post(f"/bolsillos/{bolsillo}/cierres", json={}),
    ]
    assert [r.status_code for r in intentos] == [404] * len(intentos)
    assert _leer(cliente, bolsillo)["ciclo"]["cupo"] == "1000.00"


def test_sin_jwt_se_rechaza(anonimo: TestClient):
    assert anonimo.get("/bolsillos").status_code == 401


def _gastar(cliente: TestClient, cuenta: str, categoria: str, monto: str, **cambios: object):
    return cliente.post(
        "/movimientos",
        json={
            "cuenta_id": cuenta,
            "categoria_id": categoria,
            "tipo": "gasto",
            "monto": monto,
            "fecha": "2026-03-10",
            **cambios,
        },
    )


def test_solo_consumen_los_gastos_vinculados_y_las_transferencias_no_lo_tocan(
    cliente: TestClient,
):
    categoria, cuenta = _categoria(cliente), _cuenta(cliente)
    banco = _cuenta(cliente, "Banco")
    bolsillo = _bolsillo(cliente, categoria, cuenta_ids=[cuenta], recarga_inicial="100000")["id"]
    otro = _bolsillo(cliente, categoria, nombre="Propia", recarga_inicial="100000")["id"]

    gasto = _gastar(cliente, cuenta, categoria, "30000", bolsillo_id=bolsillo)
    assert gasto.status_code == 201, gasto.text
    assert gasto.json()["bolsillo_id"] == bolsillo
    # Desde una cuenta sugerida pero sin vincular: no consume.
    assert _gastar(cliente, cuenta, categoria, "5000").json()["bolsillo_id"] is None
    transferencia = cliente.post(
        "/transferencias",
        json={
            "cuenta_origen_id": cuenta,
            "cuenta_destino_id": banco,
            "monto": "40000",
            "fecha": "2026-03-10",
        },
    )
    assert transferencia.status_code == 201, transferencia.text

    ciclo = _leer(cliente, bolsillo)["ciclo"]
    assert (ciclo["consumido"], ciclo["disponible"]) == ("30000.00", "70000.00")
    assert _leer(cliente, otro)["ciclo"]["consumido"] == "0.00"


def test_un_gasto_con_fecha_anterior_cae_en_el_ciclo_cerrado(cliente: TestClient):
    categoria, cuenta = _categoria(cliente), _cuenta(cliente)
    bolsillo = _bolsillo(cliente, categoria, recarga_inicial="100000")["id"]
    _cerrar(cliente, bolsillo, fecha_cierre="2026-03-31")

    _gastar(cliente, cuenta, categoria, "1000", bolsillo_id=bolsillo, fecha="2026-03-31")
    _gastar(cliente, cuenta, categoria, "200", bolsillo_id=bolsillo, fecha="2026-04-01")
    # Anterior al primer ciclo: no consume ninguno.
    _gastar(cliente, cuenta, categoria, "30", bolsillo_id=bolsillo, fecha="2026-02-28")

    detalle = _leer(cliente, bolsillo)
    assert detalle["ciclo"]["consumido"] == "200.00"
    assert [c["consumido"] for c in detalle["historial"]] == ["1000.00"]


def test_no_se_vincula_un_ingreso_ni_un_bolsillo_de_otra_categoria_o_ajeno(
    cliente: TestClient, cliente_de_otro: TestClient
):
    categoria, cuenta = _categoria(cliente), _cuenta(cliente)
    sueldo = _categoria(cliente, "Sueldo", "ingreso")
    bolsillo = _bolsillo(cliente, categoria)["id"]
    de_ocio = _bolsillo(cliente, _categoria(cliente, "Ocio"))["id"]
    ajeno = _bolsillo(cliente_de_otro, _categoria(cliente_de_otro))["id"]

    intentos = [
        _gastar(cliente, cuenta, sueldo, "1", tipo="ingreso", bolsillo_id=bolsillo),
        _gastar(cliente, cuenta, categoria, "1", bolsillo_id=de_ocio),
        _gastar(cliente, cuenta, categoria, "1", bolsillo_id=ajeno),
    ]

    assert [r.status_code for r in intentos] == [422] * len(intentos)
    assert cliente.get("/movimientos").json() == []


def test_editar_cambia_o_quita_el_vinculo(cliente: TestClient):
    categoria, cuenta = _categoria(cliente), _cuenta(cliente)
    ocio = _categoria(cliente, "Ocio")
    sueldo = _categoria(cliente, "Sueldo", "ingreso")
    bolsillo = _bolsillo(cliente, categoria, recarga_inicial="100000")["id"]
    de_ocio = _bolsillo(cliente, ocio, recarga_inicial="100000")["id"]
    gasto = _gastar(cliente, cuenta, categoria, "30000", bolsillo_id=bolsillo).json()["id"]
    ruta = f"/movimientos/{gasto}"

    # Cambiar la categoría (o a ingreso) sin ajustar el vínculo se rechaza y no cambia nada.
    for cambios in ({"categoria_id": ocio}, {"categoria_id": sueldo, "tipo": "ingreso"}):
        assert cliente.patch(ruta, json=cambios).status_code == 422, cambios
    # Lo que no se manda no cambia.
    assert cliente.patch(ruta, json={"monto": "10000"}).json()["bolsillo_id"] == bolsillo
    assert _leer(cliente, bolsillo)["ciclo"]["consumido"] == "10000.00"

    movido = cliente.patch(ruta, json={"categoria_id": ocio, "bolsillo_id": de_ocio})
    assert movido.status_code == 200, movido.text
    assert _leer(cliente, bolsillo)["ciclo"]["consumido"] == "0.00"
    assert _leer(cliente, de_ocio)["ciclo"]["consumido"] == "10000.00"

    assert cliente.patch(ruta, json={"bolsillo_id": None}).json()["bolsillo_id"] is None
    assert _leer(cliente, de_ocio)["ciclo"]["consumido"] == "0.00"


def test_eliminar_un_bolsillo_deja_sus_gastos_sin_vinculo(cliente: TestClient):
    categoria, cuenta = _categoria(cliente), _cuenta(cliente)
    bolsillo = _bolsillo(cliente, categoria)["id"]
    gasto = _gastar(cliente, cuenta, categoria, "30000", bolsillo_id=bolsillo).json()
    saldos = cliente.get("/cuentas").json()

    assert cliente.delete(f"/bolsillos/{bolsillo}").status_code == 204

    assert cliente.get("/movimientos").json() == [{**gasto, "bolsillo_id": None}]
    assert cliente.get("/cuentas").json() == saldos


def test_la_alerta_aparece_al_80_y_al_agotarse_y_desaparece_al_resolverse(
    cliente: TestClient, cliente_de_otro: TestClient
):
    categoria, cuenta = _categoria(cliente), _cuenta(cliente)
    bolsillo = _bolsillo(cliente, categoria, recarga_inicial="1000")["id"]

    def alertas(quien: TestClient = cliente) -> list[tuple[str, str]]:
        respuesta = quien.get("/bolsillos/alertas")
        assert respuesta.status_code == 200, respuesta.text
        return [(b["id"], b["ciclo"]["estado"]) for b in respuesta.json()]

    _gastar(cliente, cuenta, categoria, "799", bolsillo_id=bolsillo)
    assert alertas() == []
    gasto = _gastar(cliente, cuenta, categoria, "1", bolsillo_id=bolsillo).json()["id"]
    assert alertas() == [(bolsillo, "cerca")]
    _gastar(cliente, cuenta, categoria, "200", bolsillo_id=bolsillo)
    assert alertas() == [(bolsillo, "agotado")]
    assert alertas(cliente_de_otro) == []

    _recargar(cliente, bolsillo, "1000")
    assert alertas() == []
    cliente.patch(f"/movimientos/{gasto}", json={"monto": "900"})
    assert alertas() == [(bolsillo, "cerca")]
    cliente.delete(f"/movimientos/{gasto}")
    assert alertas() == []


def test_eliminar_una_recarga_solo_del_ciclo_actual(cliente: TestClient):
    bolsillo = _bolsillo(cliente, _categoria(cliente), recarga_inicial="200000")["id"]
    _recargar(cliente, bolsillo, "50000")
    nueva = next(r for r in _leer(cliente, bolsillo)["recargas"] if r["monto"] == "50000.00")

    assert cliente.delete(f"/bolsillos/{bolsillo}/recargas/{nueva['id']}").status_code == 204
    detalle = _leer(cliente, bolsillo)
    assert detalle["ciclo"]["cupo"] == "200000.00"

    vieja = detalle["recargas"][0]["id"]
    _cerrar(cliente, bolsillo, fecha_cierre="2026-03-31")
    assert cliente.delete(f"/bolsillos/{bolsillo}/recargas/{vieja}").status_code == 404


def test_no_se_elimina_una_categoria_con_bolsillos(cliente: TestClient):
    categoria = _categoria(cliente)
    bolsillo = _bolsillo(cliente, categoria)["id"]

    assert cliente.delete(f"/categorias/{categoria}").status_code == 409
    assert cliente.delete(f"/bolsillos/{bolsillo}").status_code == 204
    assert cliente.delete(f"/categorias/{categoria}").status_code == 204


def _ingresar(cliente: TestClient, cuenta: str, categoria: str, **cambios: object):
    return cliente.post(
        "/movimientos",
        json={
            "cuenta_id": cuenta,
            "categoria_id": categoria,
            "tipo": "ingreso",
            "monto": "50000",
            "fecha": "2026-03-10",
            **cambios,
        },
    )


def test_un_ingreso_recarga_el_ciclo_actual_y_la_recarga_lo_sigue(cliente: TestClient):
    cuenta, sueldo = _cuenta(cliente), _categoria(cliente, "Sueldo", "ingreso")
    bolsillo = _bolsillo(cliente, _categoria(cliente), recarga_inicial="1000")["id"]

    ingreso = _ingresar(cliente, cuenta, sueldo, recarga_bolsillo_id=bolsillo)
    assert ingreso.status_code == 201, ingreso.text
    assert ingreso.json()["recarga_bolsillo_id"] == bolsillo
    ruta = f"/movimientos/{ingreso.json()['id']}"
    assert _leer(cliente, bolsillo)["ciclo"]["cupo"] == "51000.00"

    editado = cliente.patch(ruta, json={"monto": "70000", "fecha": "2026-03-12"})
    assert editado.status_code == 200, editado.text
    detalle = _leer(cliente, bolsillo)
    assert detalle["ciclo"]["cupo"] == "71000.00"
    [recarga] = [r for r in detalle["recargas"] if r["movimiento_id"]]
    assert (recarga["monto"], recarga["fecha"]) == ("70000.00", "2026-03-12")

    assert cliente.delete(ruta).status_code == 204
    assert _leer(cliente, bolsillo)["ciclo"]["cupo"] == "1000.00"


def test_la_recarga_de_un_ingreso_no_se_elimina_suelta_ni_el_ingreso_pasa_a_gasto(
    cliente: TestClient,
):
    cuenta, sueldo = _cuenta(cliente), _categoria(cliente, "Sueldo", "ingreso")
    comida = _categoria(cliente)
    bolsillo = _bolsillo(cliente, comida)["id"]
    ingreso = _ingresar(cliente, cuenta, sueldo, recarga_bolsillo_id=bolsillo).json()
    [recarga] = _leer(cliente, bolsillo)["recargas"]
    assert recarga["movimiento_id"] == ingreso["id"]

    suelta = cliente.delete(f"/bolsillos/{bolsillo}/recargas/{recarga['id']}")
    a_gasto = cliente.patch(
        f"/movimientos/{ingreso['id']}", json={"tipo": "gasto", "categoria_id": comida}
    )

    assert (suelta.status_code, a_gasto.status_code) == (409, 422)
    assert _leer(cliente, bolsillo)["ciclo"]["cupo"] == "50000.00"
    assert cliente.get("/movimientos").json() == [ingreso]


def test_eliminar_el_bolsillo_conserva_el_ingreso_que_lo_recargo(cliente: TestClient):
    cuenta, sueldo = _cuenta(cliente), _categoria(cliente, "Sueldo", "ingreso")
    bolsillo = _bolsillo(cliente, _categoria(cliente))["id"]
    ingreso = _ingresar(cliente, cuenta, sueldo, recarga_bolsillo_id=bolsillo).json()

    assert cliente.delete(f"/bolsillos/{bolsillo}").status_code == 204

    assert cliente.get("/movimientos").json() == [{**ingreso, "recarga_bolsillo_id": None}]


def test_solo_un_ingreso_recarga_y_solo_un_bolsillo_propio(
    cliente: TestClient, cliente_de_otro: TestClient
):
    cuenta, sueldo = _cuenta(cliente), _categoria(cliente, "Sueldo", "ingreso")
    comida = _categoria(cliente)
    bolsillo = _bolsillo(cliente, comida)["id"]
    ajeno = _bolsillo(cliente_de_otro, _categoria(cliente_de_otro))["id"]

    intentos = [
        _gastar(cliente, cuenta, comida, "1", recarga_bolsillo_id=bolsillo),
        _ingresar(cliente, cuenta, sueldo, recarga_bolsillo_id=ajeno),
        _ingresar(cliente, cuenta, sueldo, recarga_bolsillo_id=cuenta),
    ]

    assert [r.status_code for r in intentos] == [422] * len(intentos)
    assert cliente.get("/movimientos").json() == []
    assert _leer(cliente_de_otro, ajeno)["recargas"] == []


def test_cerrar_con_fecha_pasada_lleva_las_recargas_posteriores_al_ciclo_nuevo(
    cliente: TestClient,
):
    bolsillo = _bolsillo(cliente, _categoria(cliente))["id"]
    _recargar(cliente, bolsillo, "200000")  # fechada el 5 de marzo

    nuevo = _cerrar(cliente, bolsillo, fecha_cierre="2026-03-04", arrastrar=True)["ciclo"]

    assert (nuevo["arrastre"], nuevo["recargado"]) == ("0.00", "200000.00")
    assert _leer(cliente, bolsillo)["historial"][0]["cupo"] == "0.00"


def test_un_bolsillo_sin_cupo_ni_gastos_no_es_alerta(cliente: TestClient):
    _bolsillo(cliente, _categoria(cliente))

    assert cliente.get("/bolsillos/alertas").json() == []


def test_lo_que_cambia_en_un_ciclo_cerrado_ajusta_el_arrastre_de_los_siguientes(
    cliente: TestClient,
):
    categoria, cuenta = _categoria(cliente), _cuenta(cliente)
    bolsillo = _bolsillo(cliente, categoria)["id"]
    _recargar(cliente, bolsillo, "50000")
    _cerrar(cliente, bolsillo, fecha_cierre="2026-03-31", arrastrar=True)
    _cerrar(cliente, bolsillo, fecha_cierre="2026-04-30", arrastrar=True)

    # Un gasto anotado tarde, con fecha del primer ciclo.
    _gastar(cliente, cuenta, categoria, "20000", bolsillo_id=bolsillo, fecha="2026-03-31")

    detalle = _leer(cliente, bolsillo)
    assert (detalle["ciclo"]["arrastre"], detalle["ciclo"]["disponible"]) == (
        "30000.00",
        "30000.00",
    )
    assert [c["disponible"] for c in detalle["historial"]] == ["30000.00", "30000.00"]
