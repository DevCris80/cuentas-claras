"""Dataset, métricas y runner de las evaluaciones, con un extractor simulado."""

from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from cuentas_claras_api.telegram.extraccion import (
    ContextoExtraccion,
    LimiteDelProveedor,
    MotivoRechazo,
    ResultadoExtraccion,
    SalidaCrudaExtractor,
)
from cuentas_claras_api.telegram.gemini import ErrorDelProveedor
from evals.casos import CATEGORIAS, CUENTAS, HOY, Caso, cargar_casos, elegir_casos
from evals.correr import REINTENTOS, Reporte, a_markdown, correr
from evals.metricas import Resultado, calcular, percentil, por_segmento

CASOS = cargar_casos()


def _salida_perfecta(caso: Caso) -> SalidaCrudaExtractor:
    if caso.rechazo is not None:
        return SalidaCrudaExtractor(
            resultado=ResultadoExtraccion.RECHAZO, motivo_rechazo=caso.rechazo[0]
        )
    p = caso.propuesta
    assert p is not None
    return SalidaCrudaExtractor(
        resultado=ResultadoExtraccion.PROPUESTA,
        tipo=p.tipo,
        monto=float(p.monto),
        cuenta=p.cuenta,
        categoria=p.categoria,
        fecha=p.fecha.isoformat(),
        descripcion=(p.descripcion or ["algo"])[0],
    )


class ExtractorPorMensaje:
    """Responde perfecto, salvo lo que se le cambie por id de caso."""

    def __init__(self, **cambios: SalidaCrudaExtractor | Exception) -> None:
        self.contextos: list[ContextoExtraccion] = []
        self._por_mensaje = {
            c.mensaje: cambios.get(c.id.replace("-", "_"), _salida_perfecta(c)) for c in CASOS
        }

    def extraer(self, contexto: ContextoExtraccion) -> SalidaCrudaExtractor:
        self.contextos.append(contexto)
        salida = self._por_mensaje[contexto.mensaje]
        if isinstance(salida, Exception):
            raise salida
        return salida


# --- Dataset ---


def test_el_dataset_tiene_mas_de_cien_casos_unicos_y_bilingues():
    assert len(CASOS) >= 100
    assert len({c.id for c in CASOS}) == len({c.mensaje for c in CASOS}) == len(CASOS)
    assert 0.65 <= sum(c.idioma == "es-CO" for c in CASOS) / len(CASOS) <= 0.75


def test_el_dataset_usa_el_catalogo_y_cubre_todo_en_los_dos_idiomas():
    cuentas = {c.nombre for c in CUENTAS}
    categorias = {(c.nombre, c.tipo) for c in CATEGORIAS}
    for caso in CASOS:
        if p := caso.propuesta:
            assert p.cuenta is None or p.cuenta in cuentas - {"Tarjeta Nu"}, caso.id
            assert p.categoria is None or (p.categoria, p.tipo) in categorias, caso.id
            assert p.fecha <= HOY, caso.id
    for idioma in ("es-CO", "en"):
        propuestas = [c.propuesta for c in CASOS if c.idioma == idioma and c.propuesta]
        assert {p.tipo for p in propuestas} == {"gasto", "ingreso"}
        assert any(p.cuenta is None for p in propuestas)
        assert any(p.categoria is None for p in propuestas)
        assert {p.categoria for p in propuestas} >= {c.nombre for c in CATEGORIAS}
    motivos = {m for c in CASOS for m in c.rechazo or []}
    assert motivos == set(MotivoRechazo)


@pytest.mark.parametrize("extra", ["", ', "rechazo": ["otro"], "propuesta": 1'])
def test_un_caso_espera_exactamente_una_cosa(extra: str):
    with pytest.raises(ValidationError):
        Caso.model_validate_json(f'{{"id": "x", "idioma": "en", "mensaje": "hi"{extra}}}')


def test_elegir_casos_filtra_y_reparte_la_muestra():
    ingles = elegir_casos(CASOS, idioma="en")
    assert {c.idioma for c in ingles} == {"en"}
    muestra = elegir_casos(CASOS, limite=10)
    assert len(muestra) == len({c.id for c in muestra}) == 10
    assert {c.idioma for c in muestra} == {"es-CO", "en"}
    assert elegir_casos(CASOS, limite=10_000) == CASOS


# --- Métricas ---


def _resultado(**cambios) -> Resultado:
    campos = dict.fromkeys(("tipo", "monto", "cuenta", "categoria", "fecha", "descripcion"), True)
    base = {
        "id": "x",
        "idioma": "en",
        "espera_rechazo": False,
        "esquema_valido": True,
        "campos": campos,
        "latencia_ms": 100,
    }
    return Resultado.model_validate(base | cambios)


def _rechazo(**cambios) -> Resultado:
    base = {"espera_rechazo": True, "campos": {}, "rechazado": True, "motivo_correcto": True}
    return _resultado(**(base | cambios))


def test_metricas_calculadas_a_mano():
    todo_mal = dict.fromkeys(
        ("tipo", "monto", "cuenta", "categoria", "fecha", "descripcion"), False
    )
    bien = _resultado().campos
    metricas = calcular(
        [
            _resultado(),
            # Solo falla la descripción: cuenta como acierto global.
            _resultado(campos=bien | {"descripcion": False}, latencia_ms=200),
            _resultado(campos=bien | {"monto": False}, latencia_ms=300),
            # Rechazó lo que debía proponer: baja la precisión.
            _resultado(campos=todo_mal, rechazado=True, latencia_ms=400),
            _rechazo(latencia_ms=500),
            _rechazo(motivo_correcto=False, latencia_ms=600),
            # Propuso lo que debía rechazar: baja el recall.
            _rechazo(rechazado=False, motivo_correcto=False, latencia_ms=700),
            # Falló el proveedor: ni rechazo ni latencia.
            _rechazo(rechazado=False, motivo_correcto=False, esquema_valido=False, latencia_ms=0),
        ]
    )

    assert metricas.casos == 8
    assert metricas.exactitud_global == 0.5
    assert metricas.exactitud_por_campo == {
        "tipo": 0.75,
        "monto": 0.5,
        "cuenta": 0.75,
        "categoria": 0.75,
        "fecha": 0.75,
        "descripcion": 0.5,
    }
    assert metricas.precision_rechazos == round(2 / 3, 4)
    assert metricas.recall_rechazos == 0.5
    assert metricas.motivo_correcto == 0.5
    assert metricas.esquema_valido == 0.875
    assert (metricas.latencia_p50_ms, metricas.latencia_p95_ms) == (400, 700)


def test_percentil_por_rango_mas_cercano():
    valores = [float(n) for n in range(100, 0, -1)]
    assert (percentil(valores, 50), percentil(valores, 95)) == (50, 95)
    assert percentil([7], 95) == 7
    assert percentil([], 50) is None


def test_sin_casos_las_metricas_quedan_vacias():
    metricas = calcular([])
    assert metricas.exactitud_global is None and metricas.precision_rechazos is None


# --- Runner ---


def test_un_extractor_perfecto_acierta_en_todo_y_en_los_dos_idiomas():
    extractor = ExtractorPorMensaje()

    resultados, completo = correr(CASOS, extractor)

    assert completo and all(r.acierto for r in resultados)
    assert {c.hoy for c in extractor.contextos} == {HOY}
    segmentos = por_segmento(resultados)
    assert set(segmentos) == {"global", "es-CO", "en"}
    assert segmentos["es-CO"].casos + segmentos["en"].casos == len(CASOS)
    for metricas in segmentos.values():
        assert metricas.exactitud_global == metricas.recall_rechazos == 1
        assert metricas.precision_rechazos == metricas.esquema_valido == 1
        assert set(metricas.exactitud_por_campo.values()) == {1}


def test_un_fallo_del_proveedor_cuenta_como_error_y_la_corrida_sigue():
    [primero, segundo] = CASOS[:2]
    extractor = ExtractorPorMensaje(**{primero.id.replace("-", "_"): ValueError("clave=secreta")})

    resultados, completo = correr([primero, segundo], extractor)

    assert completo
    assert [r.acierto for r in resultados] == [False, True]
    assert resultados[0].error == "ValueError"
    assert not resultados[0].esquema_valido


def test_un_error_del_proveedor_guarda_su_motivo():
    [primero] = CASOS[:1]
    error = ErrorDelProveedor("HTTP 503")
    extractor = ExtractorPorMensaje(**{primero.id.replace("-", "_"): error})

    resultados, _ = correr([primero], extractor)

    assert resultados[0].error == "ErrorDelProveedor: HTTP 503"


def test_ante_el_limite_de_uso_espera_cada_vez_mas_y_luego_sigue():
    class Limitado(ExtractorPorMensaje):
        fallos = 2

        def extraer(self, contexto: ContextoExtraccion) -> SalidaCrudaExtractor:
            if self.fallos:
                self.fallos -= 1
                raise LimiteDelProveedor
            return super().extraer(contexto)

    esperas: list[float] = []
    resultados, completo = correr(CASOS[:2], Limitado(), pausa=3, dormir=esperas.append)

    assert completo and all(r.acierto for r in resultados)
    assert esperas == [15, 30, 3]


def test_si_la_cuota_se_agota_la_corrida_queda_incompleta():
    tercero = CASOS[2]
    extractor = ExtractorPorMensaje(**{tercero.id.replace("-", "_"): LimiteDelProveedor()})
    esperas: list[float] = []

    resultados, completo = correr(CASOS[:5], extractor, dormir=esperas.append)

    assert not completo
    assert len(resultados) == 2
    assert len([e for e in esperas if e]) == REINTENTOS


def test_el_reporte_en_markdown_desglosa_por_idioma():
    resultados, _ = correr(elegir_casos(CASOS, idioma="en"), ExtractorPorMensaje())
    reporte = Reporte(
        modelo="modelo-x",
        fecha=datetime(2026, 1, 15, tzinfo=UTC),
        completo=False,
        metricas=por_segmento(resultados),
        resultados=resultados,
    )

    tabla = a_markdown(reporte)

    assert "Modelo `modelo-x`, 2026-01-15" in tabla and "incompleta" in tabla
    assert "| Métrica | global | es-CO | en |" in tabla
    assert "| Exactitud global | 100,0 % | — | 100,0 % |" in tabla
    assert Reporte.model_validate_json(reporte.model_dump_json()) == reporte
