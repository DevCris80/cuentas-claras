from datetime import date, timedelta

from fastapi import HTTPException, status

from cuentas_claras_api.comun.fechas import hoy_en_colombia
from cuentas_claras_api.deudas.calculo import ultimo_corte
from cuentas_claras_api.deudas.tablas import Deuda


def atender_corte(deuda: Deuda, fecha: date | None) -> None:
    """Da por atendida la cuota de manejo del corte vigente en `fecha` (sin ella, hoy).

    422 si la `Deuda` no tiene corte o la fecha es futura. No hace commit.
    """
    if deuda.dia_de_corte is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "La deuda no tiene día de corte")
    hoy = hoy_en_colombia()
    # Un día de margen: el dispositivo puede ir adelante de Colombia.
    if fecha is not None and fecha > hoy + timedelta(days=1):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Ese corte aún no ha llegado")
    corte = ultimo_corte(deuda.dia_de_corte, fecha or hoy)
    # Atender un corte viejo no reabre uno más nuevo que ya se atendió.
    deuda.ultimo_corte_atendido = max(corte, deuda.ultimo_corte_atendido or corte)
