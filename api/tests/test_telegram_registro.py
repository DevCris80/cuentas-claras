"""Registro de `Movimiento`s desde Telegram: propuesta del LLM, botones y confirmación."""

import json
import logging
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, func, insert, select, update

from cuentas_claras_api.categorias.tablas import CategoriasIniciales, TipoDeCategoria
from cuentas_claras_api.comun.fechas import hoy_en_colombia
from cuentas_claras_api.db import get_engine
from cuentas_claras_api.main import app
from cuentas_claras_api.telegram.acciones import Accion
from cuentas_claras_api.telegram.dependencias import get_extractor
from cuentas_claras_api.telegram.extraccion import (
    LimiteDelProveedor,
    MotivoRechazo,
    ResultadoExtraccion,
    SalidaCrudaExtractor,
)
from cuentas_claras_api.telegram.tablas import (
    BorradorTelegram,
    EventoLimiteTelegram,
    VinculoTelegram,
)
from tests.conftest import UsuarioDePrueba
from tests.telegram_simulado import (
    CABECERA,
    SECRETO,
    ExtractorSimulado,
    TelegramSimulado,
    configurar,
)


def _crear(cliente: TestClient, ruta: str, **datos: str) -> dict:
    respuesta = cliente.post(ruta, json=datos)
    assert respuesta.status_code == 201, respuesta.text
    return respuesta.json()


def _cuenta(cliente: TestClient, nombre: str, tipo: str = "digital") -> dict:
    return _crear(
        cliente,
        "/cuentas",
        nombre=nombre,
        tipo=tipo,
        saldo_inicial="100000",
        fecha_saldo_inicial="2026-01-01",
    )


def _vincular(usuario: UsuarioDePrueba, chat_id: int) -> None:
    with get_engine().begin() as conexion:
        conexion.execute(
            insert(VinculoTelegram).values(usuario_id=UUID(usuario.id), chat_id=chat_id)
        )


def _salida(**cambios) -> SalidaCrudaExtractor:
    base = {
        "resultado": ResultadoExtraccion.PROPUESTA,
        "tipo": TipoDeCategoria.GASTO,
        "monto": 18000,
        "cuenta": "Efectivo",
        "categoria": "Comida",
        "descripcion": "Almuerzo",
    }
    return SalidaCrudaExtractor(**(base | cambios))


def _movimientos(cliente: TestClient) -> list[dict]:
    return cliente.get("/movimientos").json()


def _cuantos(tabla: type) -> int:
    with get_engine().connect() as conexion:
        return conexion.scalar(select(func.count()).select_from(tabla)) or 0


@pytest.fixture
def catalogo(cliente: TestClient, usuario: UsuarioDePrueba) -> dict[str, dict]:
    """El usuario ya vinculado al chat 111, con dos `Cuenta`s y tres `Categoría`s."""
    _vincular(usuario, 111)
    return {
        "Efectivo": _cuenta(cliente, "Efectivo", "efectivo"),
        "Lulo": _cuenta(cliente, "Lulo"),
        "Comida": _crear(cliente, "/categorias", nombre="Comida", tipo="gasto"),
        "Transporte": _crear(cliente, "/categorias", nombre="Transporte", tipo="gasto"),
        "Salario": _crear(cliente, "/categorias", nombre="Salario", tipo="ingreso"),
    }


def test_con_la_ia_apagada_no_se_llama_al_llm(
    telegram: TelegramSimulado, extractor: ExtractorSimulado, catalogo: dict
):
    configurar(ia_habilitada=False)

    assert "desactivado" in telegram.dice("almuerzo 18 mil")
    assert extractor.contextos == []
    assert _cuantos(EventoLimiteTelegram) == 0


@pytest.mark.parametrize("texto", ["/start", "/desvincular ya", None, "   ", "a" * 501])
def test_lo_que_no_es_un_mensaje_corto_no_llega_al_llm(
    telegram: TelegramSimulado, extractor: ExtractorSimulado, catalogo: dict, texto: str | None
):
    telegram.dice(texto)

    assert extractor.contextos == []
    assert _cuantos(EventoLimiteTelegram) == 0


def test_un_chat_sin_vincular_no_llega_al_llm(
    telegram: TelegramSimulado, extractor: ExtractorSimulado
):
    assert "/vincular" in telegram.dice("almuerzo 18 mil")
    assert extractor.contextos == []


def test_un_mensaje_propone_y_solo_confirmar_registra(
    telegram: TelegramSimulado, extractor: ExtractorSimulado, cliente: TestClient, catalogo: dict
):
    extractor.salida = _salida(descripcion="Almuerzo <b> & café")

    propuesta = telegram.dice("lunch 18k cash")

    hoy = hoy_en_colombia()
    for parte in (
        "Gasto de $ 18.000",
        "Cuenta: Efectivo",
        "Categoría: Comida",
        f"Fecha: {hoy:%d/%m/%Y}",
        "Descripción: Almuerzo <b> & café",
    ):
        assert parte in propuesta
    assert _movimientos(cliente) == []

    assert "Registrado" in telegram.pulsa("Confirmar")

    [movimiento] = _movimientos(cliente)
    assert movimiento["monto"] == "18000.00"
    assert movimiento["tipo"] == "gasto"
    assert movimiento["cuenta_id"] == catalogo["Efectivo"]["id"]
    assert movimiento["categoria_id"] == catalogo["Comida"]["id"]
    assert movimiento["fecha"] == hoy.isoformat()
    assert movimiento["descripcion"] == "Almuerzo <b> & café"


def test_al_llm_solo_llega_el_mensaje_la_fecha_y_los_nombres(
    telegram: TelegramSimulado,
    extractor: ExtractorSimulado,
    cliente: TestClient,
    cliente_de_otro: TestClient,
    catalogo: dict,
):
    _cuenta(cliente_de_otro, "Ajena")
    _crear(cliente_de_otro, "/categorias", nombre="Ajena", tipo="gasto")
    extractor.salida = _salida()

    telegram.dice("almuerzo 18 mil")

    [contexto] = extractor.contextos
    assert contexto.model_dump(mode="json") == {
        "mensaje": "almuerzo 18 mil",
        "hoy": hoy_en_colombia().isoformat(),
        "cuentas": [
            {"nombre": "Efectivo", "tipo": "efectivo"},
            {"nombre": "Lulo", "tipo": "digital"},
        ],
        "categorias_gasto": ["Comida", "Transporte"],
        "categorias_ingreso": ["Salario"],
    }


def test_lo_que_falta_se_elige_con_botones_sin_volver_al_llm(
    telegram: TelegramSimulado, extractor: ExtractorSimulado, cliente: TestClient, catalogo: dict
):
    extractor.salida = _salida(
        resultado=ResultadoExtraccion.INCOMPLETO, cuenta=None, categoria="Inventada"
    )

    assert "Elige la cuenta" in telegram.dice("18 mil")
    assert {b.texto for b in telegram.botones} == {"Efectivo", "Lulo", "Cancelar"}
    assert "Elige la categoría" in telegram.pulsa("Lulo")
    # Solo las del tipo del movimiento.
    assert {b.texto for b in telegram.botones} == {"Comida", "Transporte", "Cancelar"}
    propuesta = telegram.pulsa("Transporte")
    assert "Cuenta: Lulo" in propuesta and "Categoría: Transporte" in propuesta
    assert _movimientos(cliente) == []
    telegram.pulsa("Confirmar")

    [movimiento] = _movimientos(cliente)
    assert movimiento["cuenta_id"] == catalogo["Lulo"]["id"]
    assert movimiento["categoria_id"] == catalogo["Transporte"]["id"]
    assert len(extractor.contextos) == 1
    assert _cuantos(EventoLimiteTelegram) == 1


def test_un_borrador_incompleto_no_se_puede_confirmar(
    telegram: TelegramSimulado, extractor: ExtractorSimulado, cliente: TestClient, catalogo: dict
):
    extractor.salida = _salida()
    telegram.dice("almuerzo 18 mil")
    confirmar = telegram.datos_de("Confirmar")
    # La cuenta elegida se elimina desde la app antes de confirmar.
    assert cliente.delete(f"/cuentas/{catalogo['Efectivo']['id']}").status_code == 204

    assert "Elige la cuenta" in telegram.pulsa_datos(confirmar)
    assert _movimientos(cliente) == []


@pytest.mark.parametrize("motivo", list(MotivoRechazo))
def test_lo_que_no_se_admite_se_rechaza_sin_borrador(
    telegram: TelegramSimulado, extractor: ExtractorSimulado, catalogo: dict, motivo: MotivoRechazo
):
    extractor.salida = _salida(resultado=ResultadoExtraccion.RECHAZO, motivo_rechazo=motivo)

    telegram.dice("pagué la tarjeta")

    assert telegram.botones == []
    assert _cuantos(BorradorTelegram) == 0


@pytest.mark.parametrize(
    "error", [TimeoutError("clave=secreta"), LimiteDelProveedor(), ValueError("clave=secreta")]
)
def test_un_fallo_del_proveedor_se_avisa_sin_detalles_ni_borrador(
    telegram: TelegramSimulado,
    extractor: ExtractorSimulado,
    catalogo: dict,
    error: Exception,
    caplog: pytest.LogCaptureFixture,
):
    caplog.set_level(logging.DEBUG)
    extractor.error = error

    respuesta = telegram.dice("almuerzo 18 mil")

    assert "inténtalo" in respuesta.lower()
    assert "secreta" not in respuesta + caplog.text
    assert _cuantos(BorradorTelegram) == 0


def test_sin_cuentas_de_dinero_se_indica_crear_una_y_no_se_llama_al_llm(
    telegram: TelegramSimulado, extractor: ExtractorSimulado, usuario: UsuarioDePrueba
):
    _vincular(usuario, 111)

    assert "Crea una cuenta" in telegram.dice("almuerzo 18 mil")
    assert extractor.contextos == []
    assert _cuantos(EventoLimiteTelegram) == 0


def test_un_usuario_nuevo_recibe_las_categorias_predefinidas(
    telegram: TelegramSimulado,
    extractor: ExtractorSimulado,
    cliente: TestClient,
    usuario: UsuarioDePrueba,
):
    with get_engine().begin() as conexion:
        conexion.execute(delete(CategoriasIniciales))
    _vincular(usuario, 111)
    _cuenta(cliente, "Efectivo", "efectivo")
    extractor.salida = _salida()

    assert "Categoría: Comida" in telegram.dice("almuerzo 18 mil")
    assert len(extractor.contextos[0].categorias_gasto) == 9


def test_los_topes_de_uso_del_llm_son_por_chat_y_no_cuentan_los_botones(
    telegram: TelegramSimulado,
    extractor: ExtractorSimulado,
    cliente: TestClient,
    otro_usuario: UsuarioDePrueba,
    cliente_de_otro: TestClient,
    catalogo: dict,
):
    configurar(ia_habilitada=True, llm_maximo_por_minuto=2, llm_maximo_por_dia=3)
    extractor.salida = _salida()
    telegram.dice("uno")
    telegram.dice("dos")
    confirmar = telegram.datos_de("Confirmar")

    assert "un minuto" in telegram.dice("tres")
    assert len(extractor.contextos) == 2
    assert "Registrado" in telegram.pulsa_datos(confirmar)
    _vincular(otro_usuario, 222)
    _cuenta(cliente_de_otro, "Efectivo", "efectivo")
    telegram.dice("uno", 222)
    assert len(extractor.contextos) == 3

    # Pasa el minuto: queda uno del día, y luego nada hasta mañana.
    with get_engine().begin() as conexion:
        conexion.execute(
            update(EventoLimiteTelegram).values(
                fecha_creacion=datetime.now(UTC) - timedelta(minutes=2)
            )
        )
    telegram.dice("tres")
    assert "mañana" in telegram.dice("cuatro")
    assert len(extractor.contextos) == 4


def test_un_mensaje_repetido_a_la_vez_llama_una_vez_al_llm(
    telegram: TelegramSimulado, extractor: ExtractorSimulado, catalogo: dict
):
    extractor.salida = _salida()
    repetido = telegram.update("almuerzo 18 mil")

    with ThreadPoolExecutor(6) as hilos:
        respuestas = list(hilos.map(telegram.recibe, [repetido] * 6))

    assert {r.status_code for r in respuestas} == {200}
    assert len(extractor.contextos) == 1
    assert _cuantos(BorradorTelegram) == 1


def test_confirmar_varias_veces_a_la_vez_registra_un_solo_movimiento(
    telegram: TelegramSimulado, extractor: ExtractorSimulado, cliente: TestClient, catalogo: dict
):
    extractor.salida = _salida()
    telegram.dice("almuerzo 18 mil")
    confirmar = telegram.datos_de("Confirmar")
    pulsaciones = [telegram.pulsacion(confirmar) for _ in range(6)]

    with ThreadPoolExecutor(6) as hilos:
        # Distinto `update_id` cada una, y además la primera repetida.
        list(hilos.map(telegram.recibe, [*pulsaciones, pulsaciones[0]]))

    assert len(_movimientos(cliente)) == 1
    assert sum("Registrado" in texto for _, texto in telegram.enviados) == 1
    assert "ya se registró" in telegram.pulsa_datos(confirmar)


def test_cancelar_descarta_la_propuesta(
    telegram: TelegramSimulado, extractor: ExtractorSimulado, cliente: TestClient, catalogo: dict
):
    extractor.salida = _salida()
    telegram.dice("almuerzo 18 mil")
    confirmar = telegram.datos_de("Confirmar")

    assert "descarté" in telegram.pulsa("Cancelar")
    assert "ya se canceló" in telegram.pulsa_datos(confirmar)
    assert _movimientos(cliente) == []


def test_una_propuesta_vencida_no_se_puede_confirmar(
    telegram: TelegramSimulado, extractor: ExtractorSimulado, cliente: TestClient, catalogo: dict
):
    extractor.salida = _salida()
    telegram.dice("almuerzo 18 mil")
    with get_engine().begin() as conexion:
        conexion.execute(
            update(BorradorTelegram).values(expira_en=datetime.now(UTC) - timedelta(seconds=1))
        )

    confirmar = telegram.datos_de("Confirmar")
    assert "venció" in telegram.pulsa_datos(confirmar)
    assert "venció" in telegram.pulsa_datos(confirmar)
    assert _movimientos(cliente) == []


@pytest.mark.parametrize(
    "datos",
    [
        None,
        "",
        "x",
        "ok",
        "ok:",
        "ok:%%%",
        "ok:AAAAAAAAAAAAAAAAAAAAAA",
        "ok:ñ",
        "zz:AAAA",
        "a" * 90,
    ],
)
def test_un_boton_manipulado_se_rechaza(
    telegram: TelegramSimulado, extractor: ExtractorSimulado, catalogo: dict, datos: str | None
):
    assert "ya no es válido" in telegram.pulsa_datos(datos)


def test_no_se_toca_el_borrador_de_otro_chat(
    telegram: TelegramSimulado,
    extractor: ExtractorSimulado,
    cliente: TestClient,
    cliente_de_otro: TestClient,
    otro_usuario: UsuarioDePrueba,
    catalogo: dict,
):
    _vincular(otro_usuario, 222)
    extractor.salida = _salida()
    telegram.dice("almuerzo 18 mil")
    confirmar, cancelar = telegram.datos_de("Confirmar"), telegram.datos_de("Cancelar")

    assert "ya no es válido" in telegram.pulsa_datos(confirmar, 222)
    assert "ya no es válido" in telegram.pulsa_datos(cancelar, 222)
    assert "/vincular" in telegram.pulsa_datos(confirmar, 333)

    assert _movimientos(cliente) == _movimientos(cliente_de_otro) == []
    assert "Registrado" in telegram.pulsa_datos(confirmar)


def test_no_se_elige_una_cuenta_ajena_ni_una_deuda_ni_una_categoria_de_otro_tipo(
    telegram: TelegramSimulado,
    extractor: ExtractorSimulado,
    cliente: TestClient,
    cliente_de_otro: TestClient,
    catalogo: dict,
):
    ajena = _cuenta(cliente_de_otro, "Ajena")
    extractor.salida = _salida(cuenta=None, categoria=None)
    telegram.dice("18 mil")
    boton_cuenta = telegram.datos_de("Lulo")
    telegram.pulsa("Lulo")
    boton_categoria = telegram.datos_de("Comida")

    def con_id(datos: str, registro: dict) -> str:
        accion = Accion.leer(datos)
        assert accion is not None
        return Accion(accion.tipo, accion.borrador_id, UUID(registro["id"]).hex).datos()

    for manipulado in (
        con_id(boton_cuenta, ajena),
        con_id(boton_cuenta, catalogo["Comida"]),
        con_id(boton_categoria, catalogo["Salario"]),
    ):
        assert "ya no es válid" in telegram.pulsa_datos(manipulado)
    assert "Cuenta: Lulo" in telegram.pulsa_datos(boton_categoria)


def test_los_botones_de_un_grupo_se_ignoran(
    telegram: TelegramSimulado, extractor: ExtractorSimulado, cliente: TestClient, catalogo: dict
):
    extractor.salida = _salida()
    telegram.dice("almuerzo 18 mil")
    confirmar = telegram.datos_de("Confirmar")
    enviados = len(telegram.enviados)

    casos: list[dict] = [
        {"message": {"chat": {"id": 111, "type": "group"}}},
        {"from": {"id": 999}},
        {"message": None},
    ]
    for cambios in casos:
        assert telegram.recibe(telegram.pulsacion(confirmar, **cambios)).status_code == 200

    assert len(telegram.enviados) == enviados
    assert _movimientos(cliente) == []


def test_si_se_desvincula_durante_la_llamada_al_llm_no_queda_borrador(
    telegram: TelegramSimulado, extractor: ExtractorSimulado, cliente: TestClient, catalogo: dict
):
    salida = _salida()

    class Desvincula(ExtractorSimulado):
        def extraer(self, contexto):
            assert cliente.delete("/telegram/vinculo").status_code == 204
            return salida

    app.dependency_overrides[get_extractor] = lambda: Desvincula()

    assert "/vincular" in telegram.dice("almuerzo 18 mil")
    assert _cuantos(BorradorTelegram) == 0


def test_con_muchas_categorias_los_botones_caben_en_un_mensaje(
    telegram: TelegramSimulado, extractor: ExtractorSimulado, cliente: TestClient, catalogo: dict
):
    for i in range(110):
        _crear(cliente, "/categorias", nombre=f"Cat {i}", tipo="gasto")
    extractor.salida = _salida(categoria=None)

    assert "Elige la categoría" in telegram.dice("18 mil")
    assert telegram.botones[-1].texto == "Cancelar"


def test_una_categoria_que_dejo_de_servir_se_vuelve_a_pedir(
    telegram: TelegramSimulado, extractor: ExtractorSimulado, cliente: TestClient, catalogo: dict
):
    extractor.salida = _salida()
    telegram.dice("almuerzo 18 mil")
    with get_engine().begin() as conexion:
        conexion.execute(
            update(BorradorTelegram).values(categoria_id=UUID(catalogo["Salario"]["id"]))
        )

    assert "Elige la categoría" in telegram.pulsa("Confirmar")
    assert _movimientos(cliente) == []

    telegram.pulsa("Comida")
    assert "Registrado" in telegram.pulsa("Confirmar")
    assert len(_movimientos(cliente)) == 1


def test_los_caracteres_que_postgres_no_admite_se_quitan(
    telegram: TelegramSimulado, extractor: ExtractorSimulado, cliente: TestClient, catalogo: dict
):
    extractor.salida = _salida(descripcion="Al\x00muerzo")

    assert "Descripción: Almuerzo" in telegram.dice("almuerzo\x00 18 mil")
    assert extractor.contextos[0].mensaje == "almuerzo 18 mil"
    telegram.pulsa("Corregir")
    telegram.pulsa("Descripción")
    assert "Descripción: Cena" in telegram.dice("Ce\x00na")
    telegram.pulsa("Confirmar")

    assert [m["descripcion"] for m in _movimientos(cliente)] == ["Cena"]


def test_un_caracter_unicode_incompleto_no_rompe_el_webhook(telegram: TelegramSimulado):
    # Se manda como JSON escapado: así llegaría, porque no se puede codificar en UTF-8.
    cuerpo = json.dumps(telegram.update("/vincular \ud800abc"))

    respuesta = telegram.http.post(
        "/telegram/webhook",
        content=cuerpo,
        headers={CABECERA: SECRETO, "Content-Type": "application/json"},
    )

    assert respuesta.status_code == 200
    assert "no es válido" in telegram.enviados[-1][1]
