"""Métricas de las evaluaciones: funciones puras sobre los resultados de una corrida."""

import math
from collections.abc import Iterable, Sequence
from decimal import Decimal

from pydantic import BaseModel

from cuentas_claras_api.telegram.extraccion import (
    MotivoRechazo,
    PropuestaNormalizada,
    RechazoNormalizado,
)
from cuentas_claras_api.telegram.parsers import normalizar_texto_clave
from evals.casos import CATEGORIAS, CUENTAS, Caso, Idioma

CAMPOS = ("tipo", "monto", "cuenta", "categoria", "fecha", "descripcion")
# La descripción es texto libre y se puede redactar de muchas formas: se mide aparte.
CAMPOS_EXACTOS = CAMPOS[:-1]


class Resultado(BaseModel):
    """Cómo le fue a un caso."""

    id: str
    idioma: Idioma
    espera_rechazo: bool
    # `False` si el proveedor falló o su salida no cumple el esquema.
    esquema_valido: bool
    rechazado: bool = False
    motivo: MotivoRechazo | None = None
    motivo_correcto: bool = False
    # Acierto por campo; vacío si se esperaba un rechazo.
    campos: dict[str, bool] = {}
    latencia_ms: float
    error: str | None = None

    @property
    def acierto(self) -> bool:
        if self.espera_rechazo:
            return self.rechazado
        return all(self.campos[campo] for campo in CAMPOS_EXACTOS)


class Metricas(BaseModel):
    """`None` en una métrica que no se puede calcular, por falta de casos."""

    casos: int
    exactitud_global: float | None
    exactitud_por_campo: dict[str, float | None]
    precision_rechazos: float | None
    recall_rechazos: float | None
    motivo_correcto: float | None
    esquema_valido: float | None
    latencia_p50_ms: float | None
    latencia_p95_ms: float | None


def _contiene_alguna(texto: str, claves: Sequence[str]) -> bool:
    normalizado = normalizar_texto_clave(texto)
    return not claves or any(normalizar_texto_clave(clave) in normalizado for clave in claves)


def evaluar(
    caso: Caso,
    salida: PropuestaNormalizada | RechazoNormalizado | None,
    *,
    latencia_ms: float,
    error: str | None = None,
) -> Resultado:
    """Compara lo que produjo el bot con lo esperado. `salida` es `None` si la extracción falló."""
    resultado = Resultado(
        id=caso.id,
        idioma=caso.idioma,
        espera_rechazo=caso.rechazo is not None,
        esquema_valido=salida is not None,
        latencia_ms=latencia_ms,
        error=error,
    )
    if isinstance(salida, RechazoNormalizado):
        resultado.rechazado = True
        resultado.motivo = salida.motivo
        resultado.motivo_correcto = salida.motivo in (caso.rechazo or [])
    if (esperada := caso.propuesta) is None:
        return resultado
    resultado.campos = dict.fromkeys(CAMPOS, False)
    if isinstance(salida, PropuestaNormalizada):
        cuentas = {c.id: c.nombre for c in CUENTAS}
        categorias = {c.id: c.nombre for c in CATEGORIAS}
        resultado.campos = {
            "tipo": salida.tipo == esperada.tipo,
            "monto": Decimal(salida.monto) == esperada.monto,
            "cuenta": (cuentas[salida.cuenta_id] if salida.cuenta_id else None) == esperada.cuenta,
            "categoria": (categorias[salida.categoria_id] if salida.categoria_id else None)
            == esperada.categoria,
            "fecha": salida.fecha == esperada.fecha,
            "descripcion": _contiene_alguna(salida.descripcion, esperada.descripcion),
        }
    return resultado


def _proporcion(valores: Iterable[bool]) -> float | None:
    lista = list(valores)
    return round(sum(lista) / len(lista), 4) if lista else None


def percentil(valores: Sequence[float], p: int) -> float | None:
    """Percentil por rango más cercano: siempre es un valor observado."""
    if not valores:
        return None
    ordenados = sorted(valores)
    return round(ordenados[max(math.ceil(p / 100 * len(ordenados)) - 1, 0)], 1)


def calcular(resultados: Sequence[Resultado]) -> Metricas:
    con_propuesta = [r for r in resultados if not r.espera_rechazo]
    con_rechazo = [r for r in resultados if r.espera_rechazo]
    # Un fallo del proveedor no mide cuánto tarda en responder.
    latencias = [r.latencia_ms for r in resultados if r.esquema_valido]
    return Metricas(
        casos=len(resultados),
        exactitud_global=_proporcion(r.acierto for r in resultados),
        exactitud_por_campo={c: _proporcion(r.campos[c] for r in con_propuesta) for c in CAMPOS},
        precision_rechazos=_proporcion(r.espera_rechazo for r in resultados if r.rechazado),
        recall_rechazos=_proporcion(r.rechazado for r in con_rechazo),
        motivo_correcto=_proporcion(r.motivo_correcto for r in con_rechazo if r.rechazado),
        esquema_valido=_proporcion(r.esquema_valido for r in resultados),
        latencia_p50_ms=percentil(latencias, 50),
        latencia_p95_ms=percentil(latencias, 95),
    )


def por_segmento(resultados: Sequence[Resultado]) -> dict[str, Metricas]:
    segmentos = {"global": list(resultados)}
    for idioma in ("es-CO", "en"):
        segmentos[idioma] = [r for r in resultados if r.idioma == idioma]
    return {nombre: calcular(lista) for nombre, lista in segmentos.items()}
