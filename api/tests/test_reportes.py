"""Reporte de un período: totales de ingresos y gastos, y su desglose por `Categoría`."""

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
FEBRERO = {"desde": "2026-02-01", "hasta": "2026-02-28"}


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


def test_el_resumen_de_un_periodo_trae_totales_balance_y_desglose_por_categoria(
    cliente: TestClient,
):
    lulo = _crear(cliente, "/cuentas", **LULO)
    efectivo = _crear(cliente, "/cuentas", **EFECTIVO)
    comida = _crear(cliente, "/categorias", nombre="Comida", tipo="gasto")
    salario = _crear(cliente, "/categorias", nombre="Salario", tipo="ingreso")
    _movimiento(cliente, lulo, comida, monto="20000", fecha="2026-02-01")
    _movimiento(cliente, efectivo, comida, monto="8500", fecha="2026-02-11")
    _movimiento(cliente, lulo, salario, monto="2000000", fecha="2026-02-28")

    respuesta = cliente.get("/reportes/resumen", params=FEBRERO)

    assert respuesta.status_code == 200
    assert respuesta.json() == {
        "desde": "2026-02-01",
        "hasta": "2026-02-28",
        "total_ingresos": "2000000.00",
        "total_gastos": "28500.00",
        "balance": "1971500.00",
        "gastos_por_categoria": [
            {
                "categoria_id": comida["id"],
                "nombre": "Comida",
                "color": "pizarra",
                "icono": "etiqueta",
                "total": "28500.00",
            }
        ],
        "ingresos_por_categoria": [
            {
                "categoria_id": salario["id"],
                "nombre": "Salario",
                "color": "pizarra",
                "icono": "etiqueta",
                "total": "2000000.00",
            }
        ],
    }


def test_los_movimientos_fuera_del_periodo_no_cuentan_y_los_dos_limites_son_inclusivos(
    cliente: TestClient,
):
    lulo = _crear(cliente, "/cuentas", **LULO)
    comida = _crear(cliente, "/categorias", nombre="Comida", tipo="gasto")
    salario = _crear(cliente, "/categorias", nombre="Salario", tipo="ingreso")
    _movimiento(cliente, lulo, comida, monto="70000", fecha="2026-01-31")
    _movimiento(cliente, lulo, comida, monto="20000", fecha="2026-02-01")
    _movimiento(cliente, lulo, comida, monto="5000", fecha="2026-02-28")
    _movimiento(cliente, lulo, comida, monto="900000", fecha="2026-03-01")
    _movimiento(cliente, lulo, salario, monto="2000000", fecha="2026-01-31")
    _movimiento(cliente, lulo, salario, monto="100000", fecha="2026-02-28")
    _movimiento(cliente, lulo, salario, monto="3000000", fecha="2026-03-01")

    resumen = cliente.get("/reportes/resumen", params=FEBRERO).json()

    assert resumen["total_gastos"] == "25000.00"
    assert resumen["total_ingresos"] == "100000.00"
    assert resumen["balance"] == "75000.00"
    assert resumen["gastos_por_categoria"] == [
        {
            "categoria_id": comida["id"],
            "nombre": "Comida",
            "color": "pizarra",
            "icono": "etiqueta",
            "total": "25000.00",
        }
    ]
    assert resumen["ingresos_por_categoria"] == [
        {
            "categoria_id": salario["id"],
            "nombre": "Salario",
            "color": "pizarra",
            "icono": "etiqueta",
            "total": "100000.00",
        }
    ]


def test_cada_desglose_va_del_total_mas_grande_al_mas_chico_y_los_empates_por_nombre(
    cliente: TestClient,
):
    lulo = _crear(cliente, "/cuentas", **LULO)
    transporte = _crear(cliente, "/categorias", nombre="Transporte", tipo="gasto")
    comida = _crear(cliente, "/categorias", nombre="Comida", tipo="gasto")
    arriendo = _crear(cliente, "/categorias", nombre="Arriendo", tipo="gasto")
    ocio = _crear(cliente, "/categorias", nombre="Ocio", tipo="gasto")
    _crear(cliente, "/categorias", nombre="Sin usar", tipo="gasto")
    salario = _crear(cliente, "/categorias", nombre="Salario", tipo="ingreso")
    ventas = _crear(cliente, "/categorias", nombre="Ventas", tipo="ingreso")
    _movimiento(cliente, lulo, transporte, monto="30000", fecha="2026-02-03")
    _movimiento(cliente, lulo, comida, monto="12000", fecha="2026-02-04")
    _movimiento(cliente, lulo, arriendo, monto="900000", fecha="2026-02-05")
    _movimiento(cliente, lulo, ocio, monto="30000", fecha="2026-02-06")
    _movimiento(cliente, lulo, comida, monto="8000.50", fecha="2026-02-07")
    _movimiento(cliente, lulo, ventas, monto="150000", fecha="2026-02-08")
    _movimiento(cliente, lulo, salario, monto="2000000", fecha="2026-02-09")

    resumen = cliente.get("/reportes/resumen", params=FEBRERO).json()

    assert resumen["gastos_por_categoria"] == [
        {
            "categoria_id": arriendo["id"],
            "nombre": "Arriendo",
            "color": "pizarra",
            "icono": "etiqueta",
            "total": "900000.00",
        },
        {
            "categoria_id": ocio["id"],
            "nombre": "Ocio",
            "color": "pizarra",
            "icono": "etiqueta",
            "total": "30000.00",
        },
        {
            "categoria_id": transporte["id"],
            "nombre": "Transporte",
            "color": "pizarra",
            "icono": "etiqueta",
            "total": "30000.00",
        },
        {
            "categoria_id": comida["id"],
            "nombre": "Comida",
            "color": "pizarra",
            "icono": "etiqueta",
            "total": "20000.50",
        },
    ]
    assert resumen["ingresos_por_categoria"] == [
        {
            "categoria_id": salario["id"],
            "nombre": "Salario",
            "color": "pizarra",
            "icono": "etiqueta",
            "total": "2000000.00",
        },
        {
            "categoria_id": ventas["id"],
            "nombre": "Ventas",
            "color": "pizarra",
            "icono": "etiqueta",
            "total": "150000.00",
        },
    ]
    assert resumen["total_gastos"] == "980000.50"
    assert resumen["total_ingresos"] == "2150000.00"
    assert resumen["balance"] == "1169999.50"


def test_un_periodo_sin_movimientos_da_totales_en_cero_y_desgloses_vacios(cliente: TestClient):
    lulo = _crear(cliente, "/cuentas", **LULO)
    comida = _crear(cliente, "/categorias", nombre="Comida", tipo="gasto")
    _movimiento(cliente, lulo, comida, monto="20000", fecha="2026-03-15")

    respuesta = cliente.get("/reportes/resumen", params=FEBRERO)

    assert respuesta.status_code == 200
    assert respuesta.json() == {
        "desde": "2026-02-01",
        "hasta": "2026-02-28",
        "total_ingresos": "0.00",
        "total_gastos": "0.00",
        "balance": "0.00",
        "gastos_por_categoria": [],
        "ingresos_por_categoria": [],
    }


def test_una_transferencia_dentro_del_periodo_no_cambia_ningun_total_ni_aparece_en_los_desgloses(
    cliente: TestClient,
):
    lulo = _crear(cliente, "/cuentas", **LULO)
    efectivo = _crear(cliente, "/cuentas", **EFECTIVO)
    comida = _crear(cliente, "/categorias", nombre="Comida", tipo="gasto")
    salario = _crear(cliente, "/categorias", nombre="Salario", tipo="ingreso")
    _movimiento(cliente, lulo, comida, monto="20000", fecha="2026-02-01")
    _movimiento(cliente, lulo, salario, monto="2000000", fecha="2026-02-28")
    _crear(
        cliente,
        "/transferencias",
        cuenta_origen_id=lulo["id"],
        cuenta_destino_id=efectivo["id"],
        monto="200000",
        fecha="2026-02-10",
        descripcion="Retiro de cajero",
    )

    respuesta = cliente.get("/reportes/resumen", params=FEBRERO)

    assert respuesta.json() == {
        "desde": "2026-02-01",
        "hasta": "2026-02-28",
        "total_ingresos": "2000000.00",
        "total_gastos": "20000.00",
        "balance": "1980000.00",
        "gastos_por_categoria": [
            {
                "categoria_id": comida["id"],
                "nombre": "Comida",
                "color": "pizarra",
                "icono": "etiqueta",
                "total": "20000.00",
            }
        ],
        "ingresos_por_categoria": [
            {
                "categoria_id": salario["id"],
                "nombre": "Salario",
                "color": "pizarra",
                "icono": "etiqueta",
                "total": "2000000.00",
            }
        ],
    }


def test_un_periodo_de_solo_transferencias_queda_en_cero(cliente: TestClient):
    lulo = _crear(cliente, "/cuentas", **LULO)
    efectivo = _crear(cliente, "/cuentas", **EFECTIVO)
    _crear(
        cliente,
        "/transferencias",
        cuenta_origen_id=lulo["id"],
        cuenta_destino_id=efectivo["id"],
        monto="200000",
        fecha="2026-02-10",
    )

    resumen = cliente.get("/reportes/resumen", params=FEBRERO).json()

    assert resumen["total_ingresos"] == "0.00"
    assert resumen["total_gastos"] == "0.00"
    assert resumen["balance"] == "0.00"
    assert resumen["gastos_por_categoria"] == []
    assert resumen["ingresos_por_categoria"] == []


def test_un_movimiento_anterior_a_la_fecha_de_corte_de_su_cuenta_cuenta_en_el_reporte(
    cliente: TestClient,
):
    # Es historial: ya está reflejado en el Saldo inicial, pero el reporte sí lo ve.
    lulo = _crear(cliente, "/cuentas", **LULO | {"fecha_saldo_inicial": "2026-03-01"})
    comida = _crear(cliente, "/categorias", nombre="Comida", tipo="gasto")
    salario = _crear(cliente, "/categorias", nombre="Salario", tipo="ingreso")
    _movimiento(cliente, lulo, comida, monto="45000", fecha="2026-02-14")
    _movimiento(cliente, lulo, salario, monto="1800000", fecha="2026-02-27")

    resumen = cliente.get("/reportes/resumen", params=FEBRERO).json()

    assert resumen["total_gastos"] == "45000.00"
    assert resumen["total_ingresos"] == "1800000.00"
    assert resumen["balance"] == "1755000.00"
    assert resumen["gastos_por_categoria"] == [
        {
            "categoria_id": comida["id"],
            "nombre": "Comida",
            "color": "pizarra",
            "icono": "etiqueta",
            "total": "45000.00",
        }
    ]
    assert resumen["ingresos_por_categoria"] == [
        {
            "categoria_id": salario["id"],
            "nombre": "Salario",
            "color": "pizarra",
            "icono": "etiqueta",
            "total": "1800000.00",
        }
    ]
    # El saldo, en cambio, no se movió.
    assert cliente.get(f"/cuentas/{lulo['id']}").json()["saldo"] == "1500000.00"


def test_el_desglose_de_ingresos_responde_cuanto_han_aportado_los_padres_en_el_anio(
    cliente: TestClient,
):
    lulo = _crear(cliente, "/cuentas", **LULO)
    efectivo = _crear(cliente, "/cuentas", **EFECTIVO)
    aporte = _crear(cliente, "/categorias", nombre="Aporte de los padres", tipo="ingreso")
    salario = _crear(cliente, "/categorias", nombre="Salario", tipo="ingreso")
    _movimiento(cliente, lulo, aporte, monto="300000", fecha="2026-01-15")
    _movimiento(cliente, efectivo, aporte, monto="150000", fecha="2026-06-20")
    _movimiento(cliente, lulo, aporte, monto="500000", fecha="2025-12-24")
    _movimiento(cliente, lulo, salario, monto="2000000", fecha="2026-02-28")

    resumen = cliente.get(
        "/reportes/resumen", params={"desde": "2026-01-01", "hasta": "2026-12-31"}
    ).json()

    assert resumen["ingresos_por_categoria"] == [
        {
            "categoria_id": salario["id"],
            "nombre": "Salario",
            "color": "pizarra",
            "icono": "etiqueta",
            "total": "2000000.00",
        },
        {
            "categoria_id": aporte["id"],
            "nombre": "Aporte de los padres",
            "color": "pizarra",
            "icono": "etiqueta",
            "total": "450000.00",
        },
    ]
    assert resumen["total_ingresos"] == "2450000.00"


def test_un_periodo_que_termina_antes_de_empezar_es_rechazado(cliente: TestClient):
    respuesta = cliente.get(
        "/reportes/resumen", params={"desde": "2026-03-01", "hasta": "2026-02-28"}
    )

    assert respuesta.status_code == 422
    assert respuesta.json() == {"detail": "El período no es válido: «desde» es posterior a «hasta»"}


def test_un_periodo_de_un_solo_dia_es_valido(cliente: TestClient):
    lulo = _crear(cliente, "/cuentas", **LULO)
    comida = _crear(cliente, "/categorias", nombre="Comida", tipo="gasto")
    _movimiento(cliente, lulo, comida, monto="20000", fecha="2026-02-01")
    _movimiento(cliente, lulo, comida, monto="7000", fecha="2026-02-02")

    respuesta = cliente.get(
        "/reportes/resumen", params={"desde": "2026-02-01", "hasta": "2026-02-01"}
    )

    assert respuesta.status_code == 200
    assert respuesta.json()["total_gastos"] == "20000.00"


@pytest.mark.parametrize(
    "periodo",
    [
        {},
        {"desde": "2026-02-01"},
        {"hasta": "2026-02-28"},
        {"desde": "2026-02-30", "hasta": "2026-03-01"},
        {"desde": "2026-02-01", "hasta": "28/02/2026"},
        {"desde": "febrero", "hasta": "2026-02-28"},
    ],
)
def test_un_periodo_al_que_le_falta_una_fecha_o_trae_una_mal_escrita_es_rechazado(
    cliente: TestClient, periodo: dict[str, str]
):
    assert cliente.get("/reportes/resumen", params=periodo).status_code == 422


def test_el_reporte_solo_usa_los_datos_del_usuario_autenticado(
    cliente: TestClient, cliente_de_otro: TestClient
):
    lulo = _crear(cliente, "/cuentas", **LULO)
    comida = _crear(cliente, "/categorias", nombre="Comida", tipo="gasto")
    _movimiento(cliente, lulo, comida, monto="20000", fecha="2026-02-01")
    cuenta_ajena = _crear(cliente_de_otro, "/cuentas", **LULO)
    comida_ajena = _crear(cliente_de_otro, "/categorias", nombre="Comida", tipo="gasto")
    sueldo_ajeno = _crear(cliente_de_otro, "/categorias", nombre="Sueldo", tipo="ingreso")
    _movimiento(cliente_de_otro, cuenta_ajena, comida_ajena, monto="300000", fecha="2026-02-02")
    _movimiento(cliente_de_otro, cuenta_ajena, sueldo_ajeno, monto="4000000", fecha="2026-02-03")

    respuesta = cliente.get("/reportes/resumen", params=FEBRERO)

    assert respuesta.json() == {
        "desde": "2026-02-01",
        "hasta": "2026-02-28",
        "total_ingresos": "0.00",
        "total_gastos": "20000.00",
        "balance": "-20000.00",
        "gastos_por_categoria": [
            {
                "categoria_id": comida["id"],
                "nombre": "Comida",
                "color": "pizarra",
                "icono": "etiqueta",
                "total": "20000.00",
            }
        ],
        "ingresos_por_categoria": [],
    }


def test_el_desglose_trae_el_color_y_el_icono_de_cada_categoria_para_la_grafica(
    cliente: TestClient,
):
    lulo = _crear(cliente, "/cuentas", **LULO)
    comida = _crear(
        cliente, "/categorias", nombre="Comida", tipo="gasto", color="terracota", icono="comida"
    )
    _movimiento(cliente, lulo, comida, monto="20000", fecha="2026-02-01")
    cliente.patch(f"/categorias/{comida['id']}", json={"color": "ocre"})

    resumen = cliente.get("/reportes/resumen", params=FEBRERO).json()

    assert [(c["nombre"], c["color"], c["icono"]) for c in resumen["gastos_por_categoria"]] == [
        ("Comida", "ocre", "comida")
    ]


def test_el_reporte_exige_sesion(anonimo: TestClient):
    assert anonimo.get("/reportes/resumen", params=FEBRERO).status_code == 401
