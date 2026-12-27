"""`Corregir` desde Telegram: borradores y los últimos 10 `Movimiento`s del bot, sin LLM."""

from datetime import date
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import insert

from cuentas_claras_api.categorias.tablas import TipoDeCategoria
from cuentas_claras_api.comun.fechas import hoy_en_colombia
from cuentas_claras_api.db import get_engine
from cuentas_claras_api.telegram.acciones import Accion, TipoDeAccion
from cuentas_claras_api.telegram.extraccion import ResultadoExtraccion, SalidaCrudaExtractor
from cuentas_claras_api.telegram.tablas import VinculoTelegram
from tests.conftest import UsuarioDePrueba
from tests.telegram_simulado import ExtractorSimulado, TelegramSimulado, configurar

CAMPOS = {"Monto", "Cuenta", "Categoría", "Tipo", "Fecha", "Descripción"}


def _crear(cliente: TestClient, ruta: str, **datos: str) -> dict:
    respuesta = cliente.post(ruta, json=datos)
    assert respuesta.status_code == 201, respuesta.text
    return respuesta.json()


def _movimientos(cliente: TestClient) -> list[dict]:
    return cliente.get("/movimientos").json()


@pytest.fixture
def catalogo(cliente: TestClient, usuario: UsuarioDePrueba) -> dict[str, dict]:
    with get_engine().begin() as conexion:
        conexion.execute(insert(VinculoTelegram).values(usuario_id=UUID(usuario.id), chat_id=111))
    base = {"saldo_inicial": "100000", "fecha_saldo_inicial": "2026-01-01"}
    return {
        "Efectivo": _crear(cliente, "/cuentas", nombre="Efectivo", tipo="efectivo", **base),
        "Lulo": _crear(cliente, "/cuentas", nombre="Lulo", tipo="digital", **base),
        "Comida": _crear(cliente, "/categorias", nombre="Comida", tipo="gasto"),
        "Transporte": _crear(cliente, "/categorias", nombre="Transporte", tipo="gasto"),
        "Salario": _crear(cliente, "/categorias", nombre="Salario", tipo="ingreso"),
    }


@pytest.fixture
def propuesto(
    telegram: TelegramSimulado, extractor: ExtractorSimulado, catalogo: dict
) -> TelegramSimulado:
    """El chat con una propuesta completa a la vista: 18.000 de comida en efectivo."""
    extractor.salida = SalidaCrudaExtractor(
        resultado=ResultadoExtraccion.PROPUESTA,
        tipo=TipoDeCategoria.GASTO,
        monto=18000,
        cuenta="Efectivo",
        categoria="Comida",
        descripcion="Almuerzo",
    )
    telegram.dice("almuerzo 18 mil")
    return telegram


@pytest.fixture
def registrado(propuesto: TelegramSimulado) -> TelegramSimulado:
    propuesto.pulsa("Confirmar")
    return propuesto


def _textos(telegram: TelegramSimulado) -> set[str]:
    return {b.texto for b in telegram.botones}


def test_corregir_todos_los_campos_de_una_propuesta_sin_llamar_al_llm(
    propuesto: TelegramSimulado, extractor: ExtractorSimulado, cliente: TestClient, catalogo: dict
):
    assert "corregir" in propuesto.pulsa("Corregir")
    assert _textos(propuesto) == CAMPOS | {"Confirmar", "Cancelar"}

    propuesto.pulsa("Monto")
    assert "Ingreso" not in propuesto.dice("25.500")
    for campo, texto in (("Fecha", "05/01/2026"), ("Descripción", "Nómina")):
        propuesto.pulsa("Corregir")
        propuesto.pulsa(campo)
        assert _textos(propuesto) == {"Cancelar edición"}
        propuesto.dice(texto)
    propuesto.pulsa("Corregir")
    propuesto.pulsa("Cuenta")
    assert _textos(propuesto) == {"Efectivo", "Lulo", "Cancelar edición"}
    propuesto.pulsa("Lulo")
    propuesto.pulsa("Corregir")
    propuesto.pulsa("Tipo")
    # La categoría era de gasto: hay que elegir una de ingreso antes de confirmar.
    assert "Elige la categoría" in propuesto.pulsa("Ingreso")
    resumen = propuesto.pulsa("Salario")
    assert "Ingreso de $ 25.500" in resumen
    assert _movimientos(cliente) == []
    propuesto.pulsa("Confirmar")

    [movimiento] = _movimientos(cliente)
    assert movimiento["monto"] == "25500.00"
    assert movimiento["tipo"] == "ingreso"
    assert movimiento["fecha"] == "2026-01-05"
    assert movimiento["descripcion"] == "Nómina"
    assert movimiento["cuenta_id"] == catalogo["Lulo"]["id"]
    assert movimiento["categoria_id"] == catalogo["Salario"]["id"]
    assert len(extractor.contextos) == 1


@pytest.mark.parametrize(
    ("campo", "invalido", "valido", "esperado"),
    [
        ("Monto", "mucho", "20k", "$ 20.000"),
        ("Fecha", "31/02/2026", "2026-02-28", "28/02/2026"),
        ("Descripción", "a" * 201, "Cena", "Cena"),
    ],
)
def test_un_valor_invalido_se_explica_y_se_puede_reintentar(
    propuesto: TelegramSimulado,
    extractor: ExtractorSimulado,
    campo: str,
    invalido: str,
    valido: str,
    esperado: str,
):
    propuesto.pulsa("Corregir")
    propuesto.pulsa(campo)

    propuesto.dice(invalido)
    assert _textos(propuesto) == {"Cancelar edición"}
    assert esperado in propuesto.dice(valido)
    assert len(extractor.contextos) == 1


def test_cancelar_edicion_conserva_el_valor_y_deja_de_esperar_texto(
    propuesto: TelegramSimulado, extractor: ExtractorSimulado
):
    propuesto.pulsa("Corregir")
    propuesto.pulsa("Monto")

    assert "$ 18.000" in propuesto.pulsa("Cancelar edición")
    propuesto.dice("almuerzo 20 mil")

    assert len(extractor.contextos) == 2


def test_solo_un_borrador_del_chat_espera_texto(
    propuesto: TelegramSimulado, extractor: ExtractorSimulado, cliente: TestClient
):
    primero = propuesto.datos_de("Corregir")
    propuesto.dice("almuerzo 18 mil")
    propuesto.pulsa("Corregir")
    propuesto.pulsa("Monto")
    propuesto.pulsa_datos(primero)
    propuesto.pulsa("Monto")
    propuesto.dice("5000")
    propuesto.pulsa("Confirmar")

    assert [m["monto"] for m in _movimientos(cliente)] == ["5000.00"]
    # El segundo ya no espera nada: lo siguiente es un mensaje nuevo.
    propuesto.dice("almuerzo 7 mil")
    assert len(extractor.contextos) == 3


def test_corregir_un_movimiento_registrado_cambia_solo_lo_tocado(
    registrado: TelegramSimulado, extractor: ExtractorSimulado, cliente: TestClient, catalogo: dict
):
    [antes] = _movimientos(cliente)

    registrado.pulsa("Corregir")
    assert _textos(registrado) == CAMPOS | {"Guardar cambios", "Cancelar"}
    registrado.pulsa("Monto")
    registrado.dice("20 mil")
    # Mientras tanto, la app cambia otro campo: guardar aquí no lo pisa.
    respuesta = cliente.patch(f"/movimientos/{antes['id']}", json={"descripcion": "Desde la app"})
    assert respuesta.status_code == 200
    assert _movimientos(cliente)[0]["monto"] == "18000.00"
    guardado = registrado.pulsa("Guardar cambios")

    assert "Cambios guardados" in guardado and "$ 20.000" in guardado
    assert _movimientos(cliente) == [antes | {"monto": "20000.00", "descripcion": "Desde la app"}]
    assert len(extractor.contextos) == 1
    # Se puede volver a corregir, y dejarlo sin descripción.
    registrado.pulsa("Corregir")
    registrado.pulsa("Descripción")
    registrado.dice("-")
    registrado.pulsa("Guardar cambios")
    assert _movimientos(cliente)[0]["descripcion"] == ""


def test_cambiar_el_tipo_de_un_registrado_exige_categoria_de_ese_tipo(
    registrado: TelegramSimulado, cliente: TestClient, catalogo: dict
):
    registrado.pulsa("Corregir")
    guardar = registrado.datos_de("Guardar cambios")
    registrado.pulsa("Tipo")
    registrado.pulsa("Ingreso")
    assert "Elige la categoría" in registrado.pulsa_datos(guardar)
    registrado.pulsa("Salario")
    registrado.pulsa("Guardar cambios")

    [movimiento] = _movimientos(cliente)
    assert movimiento["tipo"] == "ingreso"
    assert movimiento["categoria_id"] == catalogo["Salario"]["id"]
    assert movimiento["fecha"] == hoy_en_colombia().isoformat()


def test_cancelar_o_guardar_sin_cambios_no_toca_el_movimiento(
    registrado: TelegramSimulado, cliente: TestClient
):
    antes = _movimientos(cliente)
    corregir = registrado.datos_de("Corregir")
    registrado.pulsa_datos(corregir)
    assert "No cambiaste nada" in registrado.pulsa("Guardar cambios")
    registrado.pulsa("Monto")
    registrado.dice("1")
    guardar = registrado.datos_de("Guardar cambios")
    registrado.pulsa("Cancelar")

    assert "canceló" in registrado.pulsa_datos(guardar)
    assert _movimientos(cliente) == antes


def test_guardar_dos_veces_aplica_una(registrado: TelegramSimulado, cliente: TestClient):
    registrado.pulsa("Corregir")
    registrado.pulsa("Monto")
    registrado.dice("20 mil")
    guardar = registrado.datos_de("Guardar cambios")
    registrado.pulsa_datos(guardar)
    [movimiento] = _movimientos(cliente)
    cliente.patch(f"/movimientos/{movimiento['id']}", json={"monto": "1"})

    assert "ya se guardaron" in registrado.pulsa_datos(guardar)
    assert _movimientos(cliente)[0]["monto"] == "1.00"


def test_las_reglas_de_la_app_valen_al_guardar(
    registrado: TelegramSimulado, cliente: TestClient, catalogo: dict
):
    bolsillo = cliente.post(
        "/bolsillos",
        json={
            "nombre": "Almuerzos",
            "categoria_id": catalogo["Comida"]["id"],
            "recarga_inicial": "50000",
        },
    )
    assert bolsillo.status_code == 201, bolsillo.text
    [antes] = _movimientos(cliente)
    vinculado = cliente.patch(
        f"/movimientos/{antes['id']}", json={"bolsillo_id": bolsillo.json()["id"]}
    ).json()

    registrado.pulsa("Corregir")
    registrado.pulsa("Categoría")
    registrado.pulsa("Transporte")

    assert "no es de la categoría «Transporte»" in registrado.pulsa("Guardar cambios")
    assert _movimientos(cliente) == [vinculado]


def test_un_movimiento_eliminado_en_la_app_no_se_puede_corregir(
    registrado: TelegramSimulado, cliente: TestClient
):
    corregir = registrado.datos_de("Corregir")
    registrado.pulsa("Corregir")
    guardar = registrado.datos_de("Guardar cambios")
    registrado.pulsa("Monto")
    [movimiento] = _movimientos(cliente)
    assert cliente.delete(f"/movimientos/{movimiento['id']}").status_code == 204

    assert "ya no existe" in registrado.dice("20 mil")
    registrado.pulsa_datos(guardar)
    assert "ya no existe" in registrado.pulsa_datos(corregir)
    assert _movimientos(cliente) == []


def test_solo_se_corrigen_los_ultimos_diez_del_bot(
    registrado: TelegramSimulado, cliente: TestClient, catalogo: dict
):
    configurar(ia_habilitada=True, llm_maximo_por_minuto=100)
    primero = registrado.datos_de("Corregir")
    registrado.pulsa_datos(primero)
    registrado.pulsa("Monto")
    registrado.dice("1")
    guardar = registrado.datos_de("Guardar cambios")
    # Los que se registran en la app no cuentan.
    for _ in range(3):
        _crear(
            cliente,
            "/movimientos",
            cuenta_id=catalogo["Lulo"]["id"],
            categoria_id=catalogo["Comida"]["id"],
            tipo="gasto",
            monto="9",
            fecha=date(2026, 1, 5).isoformat(),
        )
    for _ in range(9):
        registrado.dice("almuerzo 18 mil")
        registrado.pulsa("Confirmar")
    assert "corregir" in registrado.pulsa_datos(primero)

    registrado.dice("almuerzo 18 mil")
    registrado.pulsa("Confirmar")

    assert "en la app" in registrado.pulsa_datos(primero)
    assert "en la app" in registrado.pulsa_datos(guardar)
    assert "1.00" not in {m["monto"] for m in _movimientos(cliente)}


def test_otro_chat_no_corrige_lo_ajeno(
    registrado: TelegramSimulado,
    cliente: TestClient,
    otro_usuario: UsuarioDePrueba,
):
    with get_engine().begin() as conexion:
        conexion.execute(
            insert(VinculoTelegram).values(usuario_id=UUID(otro_usuario.id), chat_id=222)
        )
    corregir = registrado.datos_de("Corregir")
    registrado.pulsa("Corregir")
    monto = registrado.datos_de("Monto")

    for datos in (corregir, monto):
        assert "ya no es válido" in registrado.pulsa_datos(datos, 222)
    # Lo que escribe el otro chat no entra en la edición de este.
    registrado.pulsa_datos(monto)
    registrado.dice("5000", 222)
    assert "$ 7.000" in registrado.dice("7000")


@pytest.mark.parametrize(
    ("tipo", "valor"),
    [
        (TipoDeAccion.EDITAR_CAMPO, "usuario_id"),
        (TipoDeAccion.EDITAR_CAMPO, ""),
        (TipoDeAccion.ELEGIR_TIPO, "otro"),
    ],
)
def test_un_campo_o_tipo_inventado_se_rechaza(
    propuesto: TelegramSimulado, tipo: TipoDeAccion, valor: str
):
    accion = Accion.leer(propuesto.datos_de("Confirmar"))
    assert accion is not None

    respuesta = propuesto.pulsa_datos(Accion(tipo, accion.borrador_id, valor).datos())

    assert "ya no es válida" in respuesta
    assert "$ 18.000" in respuesta
