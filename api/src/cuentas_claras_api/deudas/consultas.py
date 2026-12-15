from datetime import date, timedelta
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from cuentas_claras_api.comun.fechas import hoy_en_colombia
from cuentas_claras_api.cuentas.consultas import calcular_saldos
from cuentas_claras_api.cuentas.tablas import Cuenta, TipoDeCuenta
from cuentas_claras_api.deudas.calculo import mensaje_sobrepago_deuda, ultimo_corte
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


def verificar_pago_a_deuda(
    sesion: Session,
    cuenta: Cuenta,
    monto_nuevo: Decimal,
    fecha_nueva: date,
    aporte_anterior: Decimal = Decimal("0.00"),
) -> None:
    """422 si el pago o ingreso supera lo que se debe en la `Deuda`.

    El llamador debe bloquear la fila de `cuenta` (`FOR UPDATE`) en la misma transacción para
    que pagos concurrentes no pasen a la vez.
    """
    if cuenta.tipo != TipoDeCuenta.DEUDA:
        return
    saldo_actual = calcular_saldos(sesion, [cuenta])[cuenta.id]
    error = mensaje_sobrepago_deuda(
        saldo_actual=saldo_actual,
        fecha_saldo_inicial=cuenta.fecha_saldo_inicial,
        monto_nuevo=monto_nuevo,
        fecha_nueva=fecha_nueva,
        aporte_anterior=aporte_anterior,
    )
    if error is not None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, error)
