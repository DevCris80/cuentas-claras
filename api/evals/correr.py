"""Corre las evaluaciones contra el LLM configurado. Manual: gasta cuota real.

cd api && uv run python -m evals.correr --limite 10
"""

import argparse
import sys
import time
from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from pathlib import Path

from pydantic import BaseModel

from cuentas_claras_api.config import get_settings
from cuentas_claras_api.telegram.dependencias import get_extractor
from cuentas_claras_api.telegram.extraccion import (
    ExtractorDeMovimiento,
    ExtractorSinConfigurar,
    LimiteDelProveedor,
    SalidaCrudaExtractor,
    construir_contexto_minimo,
    normalizar_y_validar_propuesta,
)
from cuentas_claras_api.telegram.gemini import ErrorDelProveedor
from evals.casos import CATEGORIAS, CUENTAS, HOY, Caso, cargar_casos, elegir_casos
from evals.metricas import Metricas, Resultado, evaluar, por_segmento

REINTENTOS = 4
ESPERA_INICIAL_SEGUNDOS = 15


class Reporte(BaseModel):
    modelo: str
    fecha: datetime
    # `False` si se agotó la cuota antes de terminar: las métricas son de lo que alcanzó.
    completo: bool
    metricas: dict[str, Metricas]
    resultados: list[Resultado]


def _extraer_con_reintentos(
    extractor: ExtractorDeMovimiento, caso: Caso, dormir: Callable[[float], None]
) -> tuple[SalidaCrudaExtractor, float]:
    """La salida y su latencia en ms, sin contar las esperas por límite de uso."""
    contexto = construir_contexto_minimo(caso.mensaje, CUENTAS, CATEGORIAS, hoy=HOY)
    for intento in range(REINTENTOS + 1):
        inicio = time.perf_counter()
        try:
            salida = extractor.extraer(contexto)
        except LimiteDelProveedor:
            if intento == REINTENTOS:
                raise
            dormir(ESPERA_INICIAL_SEGUNDOS * 2**intento)
        else:
            return salida, (time.perf_counter() - inicio) * 1000
    raise AssertionError("inalcanzable")


def correr(
    casos: Sequence[Caso],
    extractor: ExtractorDeMovimiento,
    *,
    pausa: float = 0,
    dormir: Callable[[float], None] = time.sleep,
    avisar: Callable[[str], None] = lambda _: None,
) -> tuple[list[Resultado], bool]:
    """Los resultados y si se evaluaron todos los casos."""
    resultados: list[Resultado] = []
    for i, caso in enumerate(casos):
        if i:
            dormir(pausa)
        try:
            cruda, latencia = _extraer_con_reintentos(extractor, caso, dormir)
        except LimiteDelProveedor:
            avisar(f"Cuota agotada en {caso.id}: se evaluaron {i} de {len(casos)} casos")
            return resultados, False
        except ErrorDelProveedor as error:
            # Su mensaje es seguro: nunca lleva la clave ni el cuerpo de la respuesta.
            detalle = f"{type(error).__name__}: {error}"
            resultado = evaluar(caso, None, latencia_ms=0, error=detalle)
        except Exception as error:
            # Solo el tipo: el error del proveedor podría llevar datos de la petición.
            resultado = evaluar(caso, None, latencia_ms=0, error=type(error).__name__)
        else:
            # Igual que el bot: se mide lo que vería el usuario, no la salida cruda.
            salida = normalizar_y_validar_propuesta(cruda, CUENTAS, CATEGORIAS, hoy=HOY)
            resultado = evaluar(caso, salida, latencia_ms=round(latencia, 1))
        resultados.append(resultado)
        avisar(f"{caso.id} {'ok' if resultado.acierto else 'FALLA'}  {caso.mensaje}")
    return resultados, True


def _porcentaje(valor: float | None) -> str:
    return "—" if valor is None else f"{valor * 100:.1f} %".replace(".", ",")


def _milisegundos(valor: float | None) -> str:
    return "—" if valor is None else f"{valor:.0f} ms"


def a_markdown(reporte: Reporte) -> str:
    """La tabla que se publica en el README."""
    segmentos = reporte.metricas
    filas: list[tuple[str, Callable[[Metricas], str]]] = [
        ("Casos", lambda m: str(m.casos)),
        ("Exactitud global", lambda m: _porcentaje(m.exactitud_global)),
        *(
            (f"Exactitud: {campo}", lambda m, c=campo: _porcentaje(m.exactitud_por_campo[c]))
            for campo in segmentos["global"].exactitud_por_campo
        ),
        ("Rechazos: precisión", lambda m: _porcentaje(m.precision_rechazos)),
        ("Rechazos: recall", lambda m: _porcentaje(m.recall_rechazos)),
        ("Rechazos: motivo correcto", lambda m: _porcentaje(m.motivo_correcto)),
        ("Salida con esquema válido", lambda m: _porcentaje(m.esquema_valido)),
        ("Latencia p50", lambda m: _milisegundos(m.latencia_p50_ms)),
        ("Latencia p95", lambda m: _milisegundos(m.latencia_p95_ms)),
    ]
    lineas = [
        f"Modelo `{reporte.modelo}`, {reporte.fecha:%Y-%m-%d}"
        + ("." if reporte.completo else ". Corrida incompleta: se agotó la cuota."),
        "",
        f"| Métrica | {' | '.join(segmentos)} |",
        "|---" * (len(segmentos) + 1) + "|",
        *(f"| {n} | {' | '.join(f(m) for m in segmentos.values())} |" for n, f in filas),
    ]
    return "\n".join(lineas) + "\n"


def main() -> int:
    opciones = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    opciones.add_argument("--limite", type=int, help="evaluar solo una muestra de N casos")
    opciones.add_argument("--idioma", choices=["es-CO", "en"], help="evaluar solo un idioma")
    opciones.add_argument(
        "--pausa", type=float, default=5, help="segundos entre llamadas (por defecto, 5)"
    )
    opciones.add_argument(
        "--salida",
        type=Path,
        default=Path(__file__).with_name("resultados"),
        help="carpeta donde se escriben reporte.json y reporte.md",
    )
    args = opciones.parse_args()
    if args.limite is not None and args.limite < 1:
        opciones.error("--limite debe ser al menos 1")
    if args.pausa < 0:
        opciones.error("--pausa no puede ser negativa")

    ajustes = get_settings()
    extractor = get_extractor(ajustes)
    if not ajustes.ia_habilitada or isinstance(extractor, ExtractorSinConfigurar):
        print("Define IA_HABILITADA=true, GEMINI_API_KEY y GEMINI_MODEL.", file=sys.stderr)
        return 2

    casos = elegir_casos(cargar_casos(), idioma=args.idioma, limite=args.limite)
    resultados, completo = correr(
        casos, extractor, pausa=args.pausa, avisar=lambda texto: print(texto, file=sys.stderr)
    )
    if not resultados:
        return 1
    reporte = Reporte(
        modelo=ajustes.gemini_model or "",
        fecha=datetime.now(UTC),
        completo=completo,
        metricas=por_segmento(resultados),
        resultados=resultados,
    )
    args.salida.mkdir(parents=True, exist_ok=True)
    tabla = a_markdown(reporte)
    (args.salida / "reporte.json").write_text(
        reporte.model_dump_json(indent=2) + "\n", encoding="utf-8"
    )
    (args.salida / "reporte.md").write_text(tabla, encoding="utf-8")
    print(tabla)
    return 0 if completo else 1


if __name__ == "__main__":
    sys.exit(main())
