"""Deudas: Cuentas especializadas con tipo, tasa, cuota y días propios."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response

from cuentas_claras_api.main import app

LULO = {
    "nombre": "Lulo Bank",
    "tipo": "digital",
    "saldo_inicial": "1500000",
    "fecha_saldo_inicial": "2026-01-01",
}
TARJETA = {
    "nombre": "Visa",
    "tipo_deuda": "tarjeta_de_credito",
    "saldo_inicial": "-500000",
    "fecha_saldo_inicial": "2026-01-01",
    "tasa_ea": "0.245",
    "cuota": "150000",
    "dia_de_pago": 15,
    "dia_de_corte": 20,
    "cuota_de_manejo": "12000",
}
BANCARIO = {
    "nombre": "Préstamo vivienda",
    "tipo_deuda": "prestamo_bancario",
    "saldo_inicial": "-30000000",
    "fecha_saldo_inicial": "2026-01-01",
    "tasa_ea": "0.12",
    "cuota": "900000",
    "dia_de_pago": 5,
}
PERSONAL = {
    "nombre": "Préstamo de Juan",
    "tipo_deuda": "prestamo_personal",
    "saldo_inicial": "-300000",
    "fecha_saldo_inicial": "2026-02-01",
}
INEXISTENTE = "00000000-0000-4000-8000-000000000000"


def _deuda(cliente: TestClient, datos: dict, **cambios: object) -> dict:
    respuesta = cliente.post("/deudas", json=datos | cambios)
    assert respuesta.status_code == 201, respuesta.text
    return respuesta.json()


def _datos_propios(cuenta: dict) -> dict:
    """Los datos guardados de la `Deuda`, sin lo que depende del día de la consulta."""
    return {k: v for k, v in cuenta["deuda"].items() if k not in ("corte", "pago_proximo")}


def _categoria(cliente: TestClient, nombre: str = "Comida", tipo: str = "gasto") -> str:
    respuesta = cliente.post("/categorias", json={"nombre": nombre, "tipo": tipo})
    assert respuesta.status_code == 201, respuesta.text
    return respuesta.json()["id"]


def _gasto(
    cliente: TestClient, cuenta_id: str, categoria_id: str, monto: str, fecha: str = "2026-02-10"
) -> None:
    respuesta = cliente.post(
        "/movimientos",
        json={
            "cuenta_id": cuenta_id,
            "categoria_id": categoria_id,
            "tipo": "gasto",
            "monto": monto,
            "fecha": fecha,
        },
    )
    assert respuesta.status_code == 201, respuesta.text


def _transferencia(cliente: TestClient, origen: str, destino: str, monto: str) -> dict:
    respuesta = cliente.post(
        "/transferencias",
        json={
            "cuenta_origen_id": origen,
            "cuenta_destino_id": destino,
            "monto": monto,
            "fecha": "2026-02-10",
        },
    )
    assert respuesta.status_code == 201, respuesta.text
    return respuesta.json()


def _saldo(cliente: TestClient, cuenta_id: str) -> str:
    return cliente.get(f"/cuentas/{cuenta_id}").json()["saldo"]


def test_crear_los_tres_tipos_los_devuelve_con_sus_datos_propios(cliente: TestClient):
    tarjeta = _deuda(cliente, TARJETA)
    bancario = _deuda(cliente, BANCARIO)
    personal = _deuda(cliente, PERSONAL)

    assert tarjeta["tipo"] == "deuda"
    assert tarjeta["saldo"] == "-500000.00"
    assert _datos_propios(tarjeta) == {
        "tipo_deuda": "tarjeta_de_credito",
        "tasa_ea": "0.245000",
        "cuota": "150000.00",
        "dia_de_pago": 15,
        "dia_de_corte": 20,
        "cuota_de_manejo": "12000.00",
    }
    assert bancario["deuda"] == {
        "tipo_deuda": "prestamo_bancario",
        "tasa_ea": "0.120000",
        "cuota": "900000.00",
        "dia_de_pago": 5,
    }
    assert personal["deuda"] == {"tipo_deuda": "prestamo_personal"}
    assert cliente.get("/deudas").json() == [tarjeta, bancario, personal]


def test_la_lista_de_deudas_no_trae_las_cuentas_de_dinero(cliente: TestClient):
    _deuda(cliente, PERSONAL)
    cliente.post("/cuentas", json=LULO)

    deudas = cliente.get("/deudas").json()

    assert [deuda["nombre"] for deuda in deudas] == ["Préstamo de Juan"]


def test_leer_una_deuda_la_devuelve_con_su_saldo_y_sus_datos(cliente: TestClient):
    creada = _deuda(cliente, TARJETA)

    respuesta = cliente.get(f"/deudas/{creada['id']}")

    assert respuesta.status_code == 200
    assert respuesta.json() == creada


def test_leer_una_cuenta_de_dinero_como_deuda_responde_404(cliente: TestClient):
    cuenta = cliente.post("/cuentas", json=LULO).json()

    respuesta = cliente.get(f"/deudas/{cuenta['id']}")

    assert respuesta.status_code == 404


def test_editar_cambia_los_datos_de_la_cuenta_y_los_de_la_deuda(cliente: TestClient):
    creada = _deuda(cliente, TARJETA)

    respuesta = cliente.patch(
        f"/deudas/{creada['id']}",
        json={
            "nombre": "Visa Oro",
            "saldo_inicial": "-450000",
            "color": "malva",
            "tasa_ea": "0.30",
            "cuota": "200000",
            "dia_de_pago": 10,
            "dia_de_corte": 25,
            "cuota_de_manejo": None,
        },
    )

    assert respuesta.status_code == 200
    editada = respuesta.json()
    assert editada["nombre"] == "Visa Oro"
    assert editada["saldo_inicial"] == "-450000.00"
    assert editada["saldo"] == "-450000.00"
    assert editada["color"] == "malva"
    assert _datos_propios(editada) == {
        "tipo_deuda": "tarjeta_de_credito",
        "tasa_ea": "0.300000",
        "cuota": "200000.00",
        "dia_de_pago": 10,
        "dia_de_corte": 25,
    }
    assert cliente.get(f"/deudas/{creada['id']}").json() == editada


def test_editar_sin_enviar_nada_conserva_la_deuda(cliente: TestClient):
    creada = _deuda(cliente, PERSONAL)

    respuesta = cliente.patch(f"/deudas/{creada['id']}", json={})

    assert respuesta.status_code == 200
    assert respuesta.json() == creada


def test_editar_una_deuda_que_no_existe_responde_404(cliente: TestClient):
    respuesta = cliente.patch(f"/deudas/{INEXISTENTE}", json={"nombre": "Otra"})

    assert respuesta.status_code == 404


@pytest.mark.parametrize("campo", ["dia_de_corte", "cuota_de_manejo"])
@pytest.mark.parametrize("tipo_deuda", ["prestamo_bancario", "prestamo_personal"])
def test_crear_una_deuda_que_no_es_tarjeta_con_campos_de_tarjeta_se_rechaza(
    cliente: TestClient, campo: str, tipo_deuda: str
):
    valor = 20 if campo == "dia_de_corte" else "12000"
    respuesta = cliente.post("/deudas", json=PERSONAL | {"tipo_deuda": tipo_deuda, campo: valor})

    assert respuesta.status_code == 422
    assert cliente.get("/deudas").json() == []


def test_cambiar_una_tarjeta_a_prestamo_dejando_sus_campos_exclusivos_se_rechaza(
    cliente: TestClient,
):
    creada = _deuda(cliente, TARJETA)

    respuesta = cliente.patch(f"/deudas/{creada['id']}", json={"tipo_deuda": "prestamo_bancario"})

    assert respuesta.status_code == 422
    assert cliente.get(f"/deudas/{creada['id']}").json()["deuda"]["tipo_deuda"] == (
        "tarjeta_de_credito"
    )


def test_cambiar_una_tarjeta_a_prestamo_quitando_sus_campos_exclusivos_funciona(
    cliente: TestClient,
):
    creada = _deuda(cliente, TARJETA)

    respuesta = cliente.patch(
        f"/deudas/{creada['id']}",
        json={"tipo_deuda": "prestamo_bancario", "dia_de_corte": None, "cuota_de_manejo": None},
    )

    assert respuesta.status_code == 200
    assert _datos_propios(respuesta.json()) == {
        "tipo_deuda": "prestamo_bancario",
        "tasa_ea": "0.245000",
        "cuota": "150000.00",
        "dia_de_pago": 15,
    }


def test_una_compra_contra_la_deuda_aumenta_lo_que_se_debe(cliente: TestClient):
    creada = _deuda(cliente, TARJETA)
    categoria = _categoria(cliente)

    _gasto(cliente, creada["id"], categoria, "20000")

    assert cliente.get(f"/deudas/{creada['id']}").json()["saldo"] == "-520000.00"


def test_los_gastos_contra_una_deuda_cuentan_en_reportes_como_cualquier_gasto(
    cliente: TestClient,
):
    creada = _deuda(cliente, TARJETA)
    categoria = _categoria(cliente)
    _gasto(cliente, creada["id"], categoria, "20000")

    resumen = cliente.get(
        "/reportes/resumen", params={"desde": "2026-02-01", "hasta": "2026-02-28"}
    ).json()

    assert resumen["total_gastos"] == "20000.00"
    assert resumen["gastos_por_categoria"][0]["total"] == "20000.00"


def test_un_desembolso_por_transferencia_aumenta_lo_que_se_debe_y_no_cambia_los_reportes(
    cliente: TestClient,
):
    deuda = _deuda(cliente, PERSONAL)
    cuenta = cliente.post("/cuentas", json=LULO).json()

    _transferencia(cliente, deuda["id"], cuenta["id"], "200000")

    assert _saldo(cliente, deuda["id"]) == "-500000.00"
    assert _saldo(cliente, cuenta["id"]) == "1700000.00"
    resumen = cliente.get(
        "/reportes/resumen", params={"desde": "2026-02-01", "hasta": "2026-02-28"}
    ).json()
    assert (resumen["total_ingresos"], resumen["total_gastos"]) == ("0.00", "0.00")


def test_un_pago_por_transferencia_baja_el_saldo_y_no_cambia_los_reportes(
    cliente: TestClient,
):
    deuda = _deuda(cliente, TARJETA)
    cuenta = cliente.post("/cuentas", json=LULO).json()

    _transferencia(cliente, cuenta["id"], deuda["id"], "100000")

    assert _saldo(cliente, deuda["id"]) == "-400000.00"
    assert _saldo(cliente, cuenta["id"]) == "1400000.00"
    resumen = cliente.get(
        "/reportes/resumen", params={"desde": "2026-02-01", "hasta": "2026-02-28"}
    ).json()
    assert (resumen["total_ingresos"], resumen["total_gastos"]) == ("0.00", "0.00")


def test_eliminar_una_deuda_sin_movimientos_la_quita_de_la_lista(cliente: TestClient):
    creada = _deuda(cliente, PERSONAL)

    respuesta = cliente.delete(f"/deudas/{creada['id']}")

    assert respuesta.status_code == 204
    assert cliente.get("/deudas").json() == []
    assert cliente.get(f"/cuentas/{creada['id']}").status_code == 404


def test_eliminar_una_deuda_que_tiene_movimientos_responde_409(cliente: TestClient):
    creada = _deuda(cliente, TARJETA)
    _gasto(cliente, creada["id"], _categoria(cliente), "20000")

    respuesta = cliente.delete(f"/deudas/{creada['id']}")

    assert respuesta.status_code == 409
    assert respuesta.json() == {
        "detail": "No se puede eliminar una cuenta que tiene movimientos o transferencias"
    }
    assert cliente.get(f"/deudas/{creada['id']}").status_code == 200


def test_eliminar_una_deuda_que_tiene_transferencias_responde_409(cliente: TestClient):
    deuda = _deuda(cliente, PERSONAL)
    cuenta = cliente.post("/cuentas", json=LULO).json()
    _transferencia(cliente, deuda["id"], cuenta["id"], "200000")

    respuesta = cliente.delete(f"/deudas/{deuda['id']}")

    assert respuesta.status_code == 409
    assert cliente.get(f"/deudas/{deuda['id']}").status_code == 200


def test_otro_usuario_no_ve_mi_deuda_en_su_lista(cliente: TestClient, cliente_de_otro: TestClient):
    _deuda(cliente, PERSONAL)

    assert cliente_de_otro.get("/deudas").json() == []


def test_otro_usuario_no_puede_leer_editar_ni_eliminar_mi_deuda(
    cliente: TestClient, cliente_de_otro: TestClient
):
    mia = _deuda(cliente, TARJETA)

    assert cliente_de_otro.get(f"/deudas/{mia['id']}").status_code == 404
    assert (
        cliente_de_otro.patch(f"/deudas/{mia['id']}", json={"nombre": "Ajena"}).status_code == 404
    )
    assert cliente_de_otro.delete(f"/deudas/{mia['id']}").status_code == 404
    assert cliente.get(f"/deudas/{mia['id']}").json() == mia


@pytest.mark.parametrize(
    ("metodo", "ruta"),
    [
        ("GET", "/deudas"),
        ("POST", "/deudas"),
        ("GET", f"/deudas/{INEXISTENTE}"),
        ("PATCH", f"/deudas/{INEXISTENTE}"),
        ("DELETE", f"/deudas/{INEXISTENTE}"),
    ],
)
def test_sin_jwt_la_api_rechaza_cualquier_operacion_sobre_deudas(
    anonimo: TestClient, metodo: str, ruta: str
):
    respuesta = anonimo.request(metodo, ruta, json=PERSONAL)

    assert respuesta.status_code == 401


def _pagar(cliente: TestClient, origen: str, destino: str, monto: str, fecha: str) -> None:
    respuesta = cliente.post(
        "/transferencias",
        json={
            "cuenta_origen_id": origen,
            "cuenta_destino_id": destino,
            "monto": monto,
            "fecha": fecha,
        },
    )
    assert respuesta.status_code == 201, respuesta.text


def _leer(cliente: TestClient, cuenta_id: str, hoy: str) -> dict:
    respuesta = cliente.get(f"/deudas/{cuenta_id}", params={"hoy": hoy})
    assert respuesta.status_code == 200, respuesta.text
    return respuesta.json()["deuda"]


def _alertas(cliente: TestClient, hoy: str) -> list[dict]:
    respuesta = cliente.get("/deudas/alertas", params={"hoy": hoy})
    assert respuesta.status_code == 200, respuesta.text
    return respuesta.json()


def test_a_pagar_en_este_corte_descuenta_los_pagos_posteriores_al_corte(cliente: TestClient):
    banco = cliente.post("/cuentas", json=LULO).json()["id"]
    tarjeta = _deuda(cliente, TARJETA)["id"]
    comida = _categoria(cliente)
    _gasto(cliente, tarjeta, comida, "100000")  # 10 de febrero: entra en el corte del 20
    _pagar(cliente, banco, tarjeta, "50000", "2026-02-20")  # el día del corte: ya en su saldo
    _pagar(cliente, banco, tarjeta, "200000", "2026-02-21")

    corte = _leer(cliente, tarjeta, "2026-03-01")["corte"]

    assert corte["fecha"] == "2026-02-20"
    assert corte["a_pagar"] == "350000.00"

    # Un gasto posterior al corte no cambia el corte del 20, pero sí el saldo total: así pagar
    # más que el corte (900.000 > 350.000) sigue probando el tope en cero sin sobrepagar la deuda.
    _gasto(cliente, tarjeta, comida, "600000", "2026-02-22")
    _pagar(cliente, banco, tarjeta, "900000", "2026-02-25")
    assert _leer(cliente, tarjeta, "2026-03-01")["corte"]["a_pagar"] == "0.00"


def test_el_corte_del_dia_31_cae_en_el_ultimo_dia_de_un_mes_corto(cliente: TestClient):
    tarjeta = _deuda(cliente, TARJETA, dia_de_corte=31)["id"]
    comida = _categoria(cliente)
    _gasto(cliente, tarjeta, comida, "100000")

    assert _leer(cliente, tarjeta, "2026-02-28")["corte"]["fecha"] == "2026-02-28"
    assert _leer(cliente, tarjeta, "2026-02-27")["corte"]["fecha"] == "2026-01-31"
    # Al 31 de enero el gasto de febrero aún no existía.
    assert _leer(cliente, tarjeta, "2026-02-27")["corte"]["a_pagar"] == "500000.00"
    assert _leer(cliente, tarjeta, "2026-05-01")["corte"]["fecha"] == "2026-04-30"


def test_atender_la_cuota_de_manejo_la_quita_hasta_el_siguiente_corte(cliente: TestClient):
    tarjeta = _deuda(cliente, TARJETA)["id"]
    assert _leer(cliente, tarjeta, "2026-02-20")["corte"]["cuota_de_manejo_pendiente"] is True
    assert [a["id"] for a in _alertas(cliente, "2026-02-25")] == [tarjeta]

    respuesta = cliente.post(
        f"/deudas/{tarjeta}/cuota-de-manejo/atendida", params={"corte": "2026-02-20"}
    )

    assert respuesta.status_code == 204, respuesta.text
    assert _leer(cliente, tarjeta, "2026-03-19")["corte"]["cuota_de_manejo_pendiente"] is False
    assert _alertas(cliente, "2026-02-25") == []
    # Omitir no crea ningún gasto.
    assert _saldo(cliente, tarjeta) == "-500000.00"
    assert _leer(cliente, tarjeta, "2026-03-20")["corte"]["cuota_de_manejo_pendiente"] is True


def _registrar_cuota(cliente: TestClient, cuenta_id: str, categoria_id: str, **cambios: str):
    return cliente.post(
        "/movimientos",
        json={
            "cuenta_id": cuenta_id,
            "categoria_id": categoria_id,
            "tipo": "gasto",
            "monto": "12000",
            "fecha": "2026-02-25",
            "cuota_de_manejo_del_corte": "2026-02-20",
        }
        | cambios,
    )


def test_registrar_la_cuota_de_manejo_crea_el_gasto_y_la_da_por_atendida(cliente: TestClient):
    tarjeta = _deuda(cliente, TARJETA)["id"]

    respuesta = _registrar_cuota(cliente, tarjeta, _categoria(cliente))

    assert respuesta.status_code == 201, respuesta.text
    assert _saldo(cliente, tarjeta) == "-512000.00"
    assert _leer(cliente, tarjeta, "2026-02-25")["corte"]["cuota_de_manejo_pendiente"] is False
    assert _alertas(cliente, "2026-02-25") == []


def test_la_cuota_de_manejo_solo_se_atiende_con_un_gasto_de_la_tarjeta(
    cliente: TestClient, cliente_de_otro: TestClient
):
    banco = cliente.post("/cuentas", json=LULO).json()["id"]
    tarjeta = _deuda(cliente, TARJETA)["id"]
    comida = _categoria(cliente)
    sueldo = _categoria(cliente, "Sueldo", "ingreso")

    for respuesta in (
        _registrar_cuota(cliente, banco, comida),
        _registrar_cuota(cliente, tarjeta, sueldo, tipo="ingreso"),
        _registrar_cuota(cliente_de_otro, tarjeta, _categoria(cliente_de_otro)),
    ):
        assert respuesta.status_code == 422, respuesta.text
    assert cliente.get("/movimientos").json() == []
    assert _leer(cliente, tarjeta, "2026-02-25")["corte"]["cuota_de_manejo_pendiente"] is True


def test_no_se_puede_atender_un_corte_que_aun_no_llega(cliente: TestClient):
    tarjeta = _deuda(cliente, TARJETA)["id"]

    respuesta = cliente.post(
        f"/deudas/{tarjeta}/cuota-de-manejo/atendida", params={"corte": "2999-01-20"}
    )

    assert respuesta.status_code == 422


def test_un_corte_anterior_al_saldo_inicial_no_pide_cuota_de_manejo(cliente: TestClient):
    tarjeta = _deuda(cliente, TARJETA, fecha_saldo_inicial="2026-02-25")["id"]

    assert _leer(cliente, tarjeta, "2026-03-01")["corte"]["cuota_de_manejo_pendiente"] is False
    assert _leer(cliente, tarjeta, "2026-03-20")["corte"]["cuota_de_manejo_pendiente"] is True


def test_alerta_de_pago_proximo_en_los_3_dias_anteriores(cliente: TestClient):
    banco = cliente.post("/cuentas", json=LULO).json()["id"]
    prestamo = _deuda(cliente, BANCARIO)["id"]  # paga el día 5

    assert _alertas(cliente, "2026-03-01") == []
    for hoy in ("2026-03-02", "2026-03-05"):
        [alerta] = _alertas(cliente, hoy)
        assert alerta["id"] == prestamo
        assert alerta["deuda"]["pago_proximo"] == "2026-03-05"
    assert _alertas(cliente, "2026-03-06") == []

    _pagar(cliente, banco, prestamo, "30000000", "2026-03-02")
    assert _alertas(cliente, "2026-03-02") == []


def test_pagar_la_cuota_del_mes_quita_la_alerta_del_prestamo(cliente: TestClient):
    banco = cliente.post("/cuentas", json=LULO).json()["id"]
    prestamo = _deuda(cliente, BANCARIO)["id"]  # cuota de 900.000, paga el día 5

    _pagar(cliente, banco, prestamo, "500000", "2026-03-02")
    assert [a["id"] for a in _alertas(cliente, "2026-03-03")] == [prestamo]

    _pagar(cliente, banco, prestamo, "400000", "2026-03-03")
    assert _alertas(cliente, "2026-03-03") == []
    # Lo pagado en marzo no cubre la cuota de abril.
    assert [a["id"] for a in _alertas(cliente, "2026-04-03")] == [prestamo]


def test_una_tarjeta_con_el_corte_ya_pagado_no_alerta_su_pago(cliente: TestClient):
    banco = cliente.post("/cuentas", json=LULO).json()["id"]
    tarjeta = _deuda(cliente, TARJETA, cuota_de_manejo=None)["id"]  # corte 20, paga el 15
    [alerta] = _alertas(cliente, "2026-03-13")
    assert alerta["deuda"]["pago_proximo"] == "2026-03-15"

    _pagar(cliente, banco, tarjeta, "500000", "2026-03-13")

    assert _alertas(cliente, "2026-03-13") == []


def test_las_alertas_y_la_cuota_de_manejo_son_de_cada_usuario(
    cliente: TestClient, cliente_de_otro: TestClient
):
    tarjeta = _deuda(cliente, TARJETA)["id"]

    assert _alertas(cliente_de_otro, "2026-02-25") == []
    ajena = cliente_de_otro.post(f"/deudas/{tarjeta}/cuota-de-manejo/atendida")
    assert ajena.status_code == 404
    assert _leer(cliente, tarjeta, "2026-02-25")["corte"]["cuota_de_manejo_pendiente"] is True


def test_sin_dia_de_corte_no_hay_cuota_de_manejo_que_atender(cliente: TestClient):
    prestamo = _deuda(cliente, BANCARIO)["id"]

    respuesta = cliente.post(f"/deudas/{prestamo}/cuota-de-manejo/atendida")

    assert respuesta.status_code == 422


def test_el_resumen_filtrado_por_cuenta_solo_trae_los_gastos_de_la_deuda(
    cliente: TestClient, cliente_de_otro: TestClient
):
    banco = cliente.post("/cuentas", json=LULO).json()["id"]
    tarjeta = _deuda(cliente, TARJETA)["id"]
    comida = _categoria(cliente, "Comida")
    ropa = _categoria(cliente, "Ropa")
    _gasto(cliente, tarjeta, comida, "30000")
    _gasto(cliente, tarjeta, ropa, "80000")
    _gasto(cliente, banco, comida, "999000")
    _transferencia(cliente, banco, tarjeta, "50000")
    periodo = {"desde": "2026-02-01", "hasta": "2026-02-28", "cuenta_id": tarjeta}

    resumen = cliente.get("/reportes/resumen", params=periodo).json()

    assert resumen["total_gastos"] == "110000.00"
    assert resumen["total_ingresos"] == "0.00"
    assert [(g["nombre"], g["total"]) for g in resumen["gastos_por_categoria"]] == [
        ("Ropa", "80000.00"),
        ("Comida", "30000.00"),
    ]
    ajeno = cliente_de_otro.get("/reportes/resumen", params=periodo).json()
    assert ajeno["total_gastos"] == "0.00"
    assert ajeno["gastos_por_categoria"] == []


# --- Bloqueo de sobrepago ---


def _intentar_transferencia(
    cliente: TestClient, origen_id: str, destino_id: str, monto: str, fecha: str = "2026-02-10"
) -> Response:
    return cliente.post(
        "/transferencias",
        json={
            "cuenta_origen_id": origen_id,
            "cuenta_destino_id": destino_id,
            "monto": monto,
            "fecha": fecha,
        },
    )


def _intentar_movimiento(
    cliente: TestClient,
    cuenta_id: str,
    categoria_id: str,
    tipo: str,
    monto: str,
    fecha: str = "2026-02-10",
) -> Response:
    return cliente.post(
        "/movimientos",
        json={
            "cuenta_id": cuenta_id,
            "categoria_id": categoria_id,
            "tipo": tipo,
            "monto": monto,
            "fecha": fecha,
        },
    )


def test_pagar_una_deuda_por_encima_de_lo_debido_por_transferencia_se_rechaza(
    cliente: TestClient,
):
    banco = cliente.post("/cuentas", json=LULO).json()["id"]
    deuda = _deuda(cliente, PERSONAL, saldo_inicial="-200000")["id"]
    con_centavos = _deuda(cliente, PERSONAL, nombre="Con centavos", saldo_inicial="-200000.50")[
        "id"
    ]

    rechazo = _intentar_transferencia(cliente, banco, deuda, "500000")
    assert rechazo.status_code == 422
    assert rechazo.json() == {"detail": "Solo debes $ 200.000"}
    assert cliente.get("/transferencias").json() == []
    assert _saldo(cliente, deuda) == "-200000.00"
    assert _saldo(cliente, banco) == "1500000.00"

    rechazo_centavos = _intentar_transferencia(cliente, banco, con_centavos, "200000.51")
    assert rechazo_centavos.status_code == 422
    assert rechazo_centavos.json() == {"detail": "Solo debes $ 200.000,50"}

    exacto = _intentar_transferencia(cliente, banco, con_centavos, "200000.50")
    assert exacto.status_code == 201, exacto.text
    assert _saldo(cliente, con_centavos) == "0.00"

    al_dia = _intentar_transferencia(cliente, banco, con_centavos, "1")
    assert al_dia.status_code == 422
    assert al_dia.json() == {"detail": "Esta deuda ya está al día"}


def test_registrar_un_ingreso_sobre_una_deuda_por_encima_de_lo_debido_se_rechaza(
    cliente: TestClient,
):
    banco = cliente.post("/cuentas", json=LULO).json()["id"]
    deuda = _deuda(cliente, PERSONAL, saldo_inicial="-200000")["id"]
    salario = _categoria(cliente, "Salario", "ingreso")
    comida = _categoria(cliente, "Comida", "gasto")

    rechazo = _intentar_movimiento(cliente, deuda, salario, "ingreso", "500000")
    assert rechazo.status_code == 422
    assert rechazo.json() == {"detail": "Solo debes $ 200.000"}
    assert cliente.get("/movimientos").json() == []
    assert _saldo(cliente, deuda) == "-200000.00"

    exacto = _intentar_movimiento(cliente, deuda, salario, "ingreso", "200000")
    assert exacto.status_code == 201, exacto.text
    assert _saldo(cliente, deuda) == "0.00"

    al_dia = _intentar_movimiento(cliente, deuda, salario, "ingreso", "1")
    assert al_dia.status_code == 422
    assert al_dia.json() == {"detail": "Esta deuda ya está al día"}

    # Los gastos sobre la deuda y los ingresos en cuentas normales siguen sin límite.
    assert _intentar_movimiento(cliente, deuda, comida, "gasto", "50000").status_code == 201
    assert _saldo(cliente, deuda) == "-50000.00"
    assert _intentar_movimiento(cliente, banco, salario, "ingreso", "900000").status_code == 201


def test_pago_o_ingreso_anterior_al_saldo_inicial_pasa_y_salidas_no_tienen_limite(
    cliente: TestClient,
):
    banco = cliente.post("/cuentas", json=LULO).json()["id"]
    deuda = _deuda(cliente, PERSONAL, saldo_inicial="-200000", fecha_saldo_inicial="2026-02-01")[
        "id"
    ]
    salario = _categoria(cliente, "Salario", "ingreso")

    pago_viejo = _intentar_transferencia(cliente, banco, deuda, "900000", "2026-01-31")
    ingreso_viejo = _intentar_movimiento(cliente, deuda, salario, "ingreso", "900000", "2026-01-15")
    desembolso = _intentar_transferencia(cliente, deuda, banco, "900000", "2026-02-10")

    assert pago_viejo.status_code == 201, pago_viejo.text
    assert ingreso_viejo.status_code == 201, ingreso_viejo.text
    assert desembolso.status_code == 201, desembolso.text
    assert _saldo(cliente, deuda) == "-1100000.00"


def test_editar_transferencia_hacia_deuda_cuenta_su_monto_y_valida_destino_y_fecha(
    cliente: TestClient,
):
    banco = cliente.post("/cuentas", json=LULO).json()["id"]
    efectivo = cliente.post(
        "/cuentas", json=LULO | {"nombre": "Efectivo", "tipo": "efectivo"}
    ).json()["id"]
    deuda = _deuda(cliente, PERSONAL, saldo_inicial="-300000", fecha_saldo_inicial="2026-02-01")[
        "id"
    ]

    pago = _transferencia(cliente, banco, deuda, "200000")
    assert _saldo(cliente, deuda) == "-100000.00"

    # Cuenta su propio monto anterior (200.000): subirlo a 300.000 pasa, a 300.001 falla.
    subido = cliente.patch(f"/transferencias/{pago['id']}", json={"monto": "300000"})
    assert subido.status_code == 200, subido.text
    assert _saldo(cliente, deuda) == "0.00"

    sobrepago = cliente.patch(f"/transferencias/{pago['id']}", json={"monto": "300001"})
    assert sobrepago.status_code == 422
    assert sobrepago.json() == {"detail": "Solo debes $ 300.000"}
    assert _saldo(cliente, deuda) == "0.00"

    # Un pago anterior al corte no contaba en el saldo: pasarlo a después del corte falla.
    vieja = _intentar_transferencia(cliente, banco, deuda, "400000", "2026-01-20").json()
    mover_a_hoy = cliente.patch(f"/transferencias/{vieja['id']}", json={"fecha": "2026-02-15"})
    assert mover_a_hoy.status_code == 422
    assert mover_a_hoy.json() == {"detail": "Esta deuda ya está al día"}

    # Pasar el pago actual a antes del corte libera el saldo de la deuda aunque suba el monto.
    mover_antes = cliente.patch(
        f"/transferencias/{pago['id']}", json={"fecha": "2026-01-25", "monto": "500000"}
    )
    assert mover_antes.status_code == 200, mover_antes.text
    assert _saldo(cliente, deuda) == "-300000.00"

    # Mover una transferencia de otra cuenta hacia la deuda también valida el tope.
    otra = _transferencia(cliente, banco, efectivo, "400000")
    hacia_deuda = cliente.patch(f"/transferencias/{otra['id']}", json={"cuenta_destino_id": deuda})
    assert hacia_deuda.status_code == 422
    assert hacia_deuda.json() == {"detail": "Solo debes $ 300.000"}

    # Invertir un desembolso (deuda -> banco) descuenta el efecto negativo que tenía en la deuda.
    desembolso = _transferencia(cliente, deuda, banco, "200000")
    assert _saldo(cliente, deuda) == "-500000.00"
    invertir_alto = cliente.patch(
        f"/transferencias/{desembolso['id']}",
        json={"cuenta_origen_id": banco, "cuenta_destino_id": deuda, "monto": "400000"},
    )
    assert invertir_alto.status_code == 422
    assert invertir_alto.json() == {"detail": "Solo debes $ 300.000"}

    invertir_justo = cliente.patch(
        f"/transferencias/{desembolso['id']}",
        json={"cuenta_origen_id": banco, "cuenta_destino_id": deuda, "monto": "300000"},
    )
    assert invertir_justo.status_code == 200, invertir_justo.text
    assert _saldo(cliente, deuda) == "0.00"

    # Sacar la transferencia de la deuda hacia una cuenta normal siempre se permite.
    sacar = cliente.patch(
        f"/transferencias/{desembolso['id']}", json={"cuenta_destino_id": efectivo}
    )
    assert sacar.status_code == 200, sacar.text
    assert _saldo(cliente, deuda) == "-300000.00"


def test_editar_movimiento_sobre_deuda_valida_monto_fecha_cuenta_y_tipo(cliente: TestClient):
    banco = cliente.post("/cuentas", json=LULO).json()["id"]
    deuda = _deuda(cliente, PERSONAL, saldo_inicial="-200000", fecha_saldo_inicial="2026-02-01")[
        "id"
    ]
    comida = _categoria(cliente, "Comida", "gasto")
    salario = _categoria(cliente, "Salario", "ingreso")

    gasto = _intentar_movimiento(cliente, deuda, comida, "gasto", "50000").json()
    assert _saldo(cliente, deuda) == "-250000.00"

    # Cambiar el gasto de 50.000 a ingreso descuenta ese gasto: solo se deben 200.000.
    a_ingreso_alto = cliente.patch(
        f"/movimientos/{gasto['id']}",
        json={"tipo": "ingreso", "categoria_id": salario, "monto": "250000"},
    )
    assert a_ingreso_alto.status_code == 422
    assert a_ingreso_alto.json() == {"detail": "Solo debes $ 200.000"}
    assert _saldo(cliente, deuda) == "-250000.00"

    a_ingreso_justo = cliente.patch(
        f"/movimientos/{gasto['id']}",
        json={"tipo": "ingreso", "categoria_id": salario, "monto": "200000"},
    )
    assert a_ingreso_justo.status_code == 200, a_ingreso_justo.text
    assert _saldo(cliente, deuda) == "0.00"

    subir_ingreso = cliente.patch(f"/movimientos/{gasto['id']}", json={"monto": "210000"})
    assert subir_ingreso.status_code == 422
    assert subir_ingreso.json() == {"detail": "Solo debes $ 200.000"}

    # Fecha anterior al saldo inicial -> posterior al saldo inicial se rechaza si sobrepaga.
    ing_viejo = _intentar_movimiento(
        cliente, deuda, salario, "ingreso", "300000", "2026-01-15"
    ).json()
    assert (
        cliente.patch(f"/movimientos/{ing_viejo['id']}", json={"fecha": "2026-02-10"}).status_code
        == 422
    )

    # Mover un ingreso desde otra cuenta hacia la deuda se rechaza si sobrepaga.
    ing_banco = _intentar_movimiento(cliente, banco, salario, "ingreso", "300000").json()
    mover_a_deuda = cliente.patch(f"/movimientos/{ing_banco['id']}", json={"cuenta_id": deuda})
    assert mover_a_deuda.status_code == 422
    assert mover_a_deuda.json() == {"detail": "Esta deuda ya está al día"}

    # Volver el ingreso a gasto siempre pasa.
    assert (
        cliente.patch(
            f"/movimientos/{gasto['id']}", json={"tipo": "gasto", "categoria_id": comida}
        ).status_code
        == 200
    )


def test_deuda_ya_sobrepagada_permite_ediciones_que_no_aumentan_el_sobrepago(
    cliente: TestClient,
):
    banco = cliente.post("/cuentas", json=LULO).json()["id"]
    deuda = _deuda(cliente, PERSONAL, saldo_inicial="-200000")["id"]
    comida = _categoria(cliente, "Comida", "gasto")
    salario = _categoria(cliente, "Salario", "ingreso")

    gasto = _intentar_movimiento(cliente, deuda, comida, "gasto", "50000").json()
    pago = _transferencia(cliente, banco, deuda, "200000")
    ingreso = _intentar_movimiento(cliente, deuda, salario, "ingreso", "50000").json()
    assert _saldo(cliente, deuda) == "0.00"

    # Borrar un gasto o corregir el saldo inicial de la deuda queda sin restricciones.
    assert cliente.delete(f"/movimientos/{gasto['id']}").status_code == 204
    assert _saldo(cliente, deuda) == "50000.00"
    assert cliente.patch(f"/deudas/{deuda}", json={"saldo_inicial": "-190000"}).status_code == 200
    assert _saldo(cliente, deuda) == "60000.00"
    assert cliente.patch(f"/deudas/{deuda}", json={"saldo_inicial": "-200000"}).status_code == 200
    assert _saldo(cliente, deuda) == "50000.00"

    # Editar descripción o bajar monto se permite aunque la deuda siga sobrepagada.
    ruta_pago = f"/transferencias/{pago['id']}"
    assert cliente.patch(ruta_pago, json={"descripcion": "Abono"}).status_code == 200
    assert cliente.patch(ruta_pago, json={"monto": "180000"}).status_code == 200
    assert _saldo(cliente, deuda) == "30000.00"
    assert cliente.patch(ruta_pago, json={"monto": "190000"}).status_code == 422

    ruta_ingreso = f"/movimientos/{ingreso['id']}"
    assert cliente.patch(ruta_ingreso, json={"descripcion": "Nota"}).status_code == 200
    assert cliente.patch(ruta_ingreso, json={"monto": "40000"}).status_code == 200
    assert _saldo(cliente, deuda) == "20000.00"
    assert cliente.patch(ruta_ingreso, json={"monto": "45000"}).status_code == 422


def test_pagos_concurrentes_a_una_deuda_no_pueden_sobrepagarla(cliente: TestClient):
    banco = cliente.post("/cuentas", json=LULO).json()["id"]
    deuda = _deuda(cliente, PERSONAL, saldo_inicial="-200000")["id"]
    salario = _categoria(cliente, "Salario", "ingreso")
    cabeceras = {"Authorization": cliente.headers["authorization"]}
    barrera = Barrier(2)

    def pagar_por_transferencia() -> int:
        with TestClient(app, headers=cabeceras) as c:
            barrera.wait()
            return _intentar_transferencia(c, banco, deuda, "150000").status_code

    def pagar_por_ingreso() -> int:
        with TestClient(app, headers=cabeceras) as c:
            barrera.wait()
            return _intentar_movimiento(c, deuda, salario, "ingreso", "150000").status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        f1 = pool.submit(pagar_por_transferencia)
        f2 = pool.submit(pagar_por_ingreso)
        codigos = sorted((f1.result(), f2.result()))

    assert codigos == [201, 422]
    assert _saldo(cliente, deuda) == "-50000.00"
