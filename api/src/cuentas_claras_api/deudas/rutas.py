from datetime import date, timedelta
from uuid import UUID

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from cuentas_claras_api.auth import Usuario, UsuarioActual
from cuentas_claras_api.comun.fechas import hoy_en_colombia
from cuentas_claras_api.comun.propios import propio
from cuentas_claras_api.cuentas.consultas import calcular_saldos, recibido_despues_de
from cuentas_claras_api.cuentas.respuestas import CuentaDeDeuda
from cuentas_claras_api.cuentas.rutas import con_saldo
from cuentas_claras_api.cuentas.tablas import Cuenta, TipoDeCuenta
from cuentas_claras_api.db import Sesion
from cuentas_claras_api.deudas.calculo import a_pagar, proximo_dia, ultimo_corte
from cuentas_claras_api.deudas.consultas import atender_corte
from cuentas_claras_api.deudas.peticiones import DeudaEditada, DeudaNueva
from cuentas_claras_api.deudas.respuestas import CorteLeido
from cuentas_claras_api.deudas.tablas import Deuda, TipoDeDeuda

router = APIRouter(prefix="/deudas", tags=["deudas"])

DIAS_DE_AVISO = 3

# Los campos de `Deuda` y los de su `Cuenta` se editan en una sola petición.
CAMPOS_DE_CUENTA = {"nombre", "saldo_inicial", "fecha_saldo_inicial", "color"}
CAMPOS_DE_DEUDA = {
    "tipo_deuda",
    "tasa_ea",
    "cuota",
    "dia_de_pago",
    "dia_de_corte",
    "cuota_de_manejo",
}


def _deuda_propia(sesion: Session, usuario: Usuario, cuenta_id: UUID) -> tuple[Cuenta, Deuda]:
    """La `Cuenta` y los datos de su `Deuda`, o 404 si no existen o son de otro usuario."""
    deuda = sesion.get(Deuda, cuenta_id)
    if deuda is None or deuda.usuario_id != usuario.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "La deuda no existe")
    cuenta = propio(sesion, Cuenta, usuario, cuenta_id, "La deuda no existe")
    return cuenta, deuda


def _con_vencimientos(
    sesion: Session, cuentas: list[Cuenta], hoy: date | None
) -> list[CuentaDeDeuda]:
    """Las `Deuda`s con su último corte y su pago próximo vistos desde `hoy`."""
    hoy = hoy or hoy_en_colombia()
    leidas = [CuentaDeDeuda.model_validate(c.model_dump()) for c in con_saldo(sesion, cuentas)]
    for cuenta, leida in zip(cuentas, leidas, strict=True):
        deuda = leida.deuda
        if deuda.dia_de_corte is not None:
            fecha = ultimo_corte(deuda.dia_de_corte, hoy)
            atendido = sesion.get_one(Deuda, cuenta.id).ultimo_corte_atendido
            deuda.corte = CorteLeido(
                fecha=fecha,
                a_pagar=a_pagar(
                    calcular_saldos(sesion, [cuenta], hasta=fecha)[cuenta.id],
                    recibido_despues_de(sesion, cuenta, fecha),
                ),
                # Un corte anterior al `Saldo inicial` ya trae su cuota incluida.
                cuota_de_manejo_pendiente=deuda.cuota_de_manejo is not None
                and fecha >= cuenta.fecha_saldo_inicial
                and (atendido is None or atendido < fecha),
            )
        if deuda.dia_de_pago is not None:
            pago = proximo_dia(deuda.dia_de_pago, hoy)
            if deuda.corte:
                debe = deuda.corte.a_pagar > 0
            else:
                # Sin corte, la cuota de este pago está cubierta si desde el pago anterior ya
                # entró su valor (o cualquier abono, si no se configuró cuota).
                anterior = ultimo_corte(deuda.dia_de_pago, pago - timedelta(days=1))
                abonado = recibido_despues_de(sesion, cuenta, anterior)
                cubierta = abonado >= deuda.cuota if deuda.cuota else abonado > 0
                debe = leida.saldo < 0 and not cubierta
            if debe and (pago - hoy).days <= DIAS_DE_AVISO:
                deuda.pago_proximo = pago
    return leidas


def _validar_campos_de_tarjeta(
    tipo_deuda: TipoDeDeuda,
    dia_de_corte: int | None,
    cuota_de_manejo: object | None,
) -> None:
    """422 si una deuda que no es tarjeta lleva sus campos exclusivos."""
    if tipo_deuda != TipoDeDeuda.TARJETA_DE_CREDITO and (
        dia_de_corte is not None or cuota_de_manejo is not None
    ):
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "El día de corte y la cuota de manejo solo aplican a una tarjeta de crédito",
        )


@router.post("", status_code=status.HTTP_201_CREATED, response_model_exclude_none=True)
def crear_deuda(datos: DeudaNueva, usuario: UsuarioActual, sesion: Sesion) -> CuentaDeDeuda:
    """Crea una `Deuda`: su `Cuenta` y sus datos propios (tipo, tasa, cuota, días)."""
    _validar_campos_de_tarjeta(datos.tipo_deuda, datos.dia_de_corte, datos.cuota_de_manejo)
    valores = datos.model_dump()
    cuenta = Cuenta(
        usuario_id=usuario.id,
        tipo=TipoDeCuenta.DEUDA,
        **{campo: valores[campo] for campo in CAMPOS_DE_CUENTA},
    )
    sesion.add(cuenta)
    sesion.flush()
    sesion.add(
        Deuda(
            cuenta_id=cuenta.id,
            usuario_id=usuario.id,
            **{campo: valores[campo] for campo in CAMPOS_DE_DEUDA},
        )
    )
    sesion.commit()
    return _con_vencimientos(sesion, [cuenta], None)[0]


@router.get("", response_model_exclude_none=True)
def listar_deudas(
    usuario: UsuarioActual, sesion: Sesion, hoy: date | None = None
) -> list[CuentaDeDeuda]:
    """Las `Deuda`s del usuario con su saldo, de la más antigua a la más reciente."""
    cuentas = sesion.scalars(
        select(Cuenta)
        .join(Deuda, Deuda.cuenta_id == Cuenta.id)
        .where(Cuenta.usuario_id == usuario.id)
        .order_by(Cuenta.fecha_creacion, Cuenta.id)
    ).all()
    return _con_vencimientos(sesion, list(cuentas), hoy)


@router.get("/alertas", response_model_exclude_none=True)
def listar_alertas_de_deudas(
    usuario: UsuarioActual, sesion: Sesion, hoy: date | None = None
) -> list[CuentaDeDeuda]:
    """Las `Deuda`s con pago en los próximos 3 días o cuota de manejo por atender."""
    return [
        cuenta
        for cuenta in listar_deudas(usuario, sesion, hoy)
        if (deuda := cuenta.deuda)
        and (deuda.pago_proximo or (deuda.corte and deuda.corte.cuota_de_manejo_pendiente))
    ]


@router.get("/{cuenta_id}", response_model_exclude_none=True)
def leer_deuda(
    cuenta_id: UUID, usuario: UsuarioActual, sesion: Sesion, hoy: date | None = None
) -> CuentaDeDeuda:
    """Una `Deuda` del usuario con su saldo y sus datos propios."""
    cuenta, _ = _deuda_propia(sesion, usuario, cuenta_id)
    return _con_vencimientos(sesion, [cuenta], hoy)[0]


@router.post("/{cuenta_id}/cuota-de-manejo/atendida", status_code=status.HTTP_204_NO_CONTENT)
def atender_cuota_de_manejo(
    cuenta_id: UUID, usuario: UsuarioActual, sesion: Sesion, corte: date | None = None
) -> None:
    """Omite la cuota de manejo del corte vigente en `corte` (sin él, el de hoy).

    No crea ningún gasto: para registrarla, `POST /movimientos` con `cuota_de_manejo_del_corte`.
    """
    _, deuda = _deuda_propia(sesion, usuario, cuenta_id)
    atender_corte(deuda, corte)
    sesion.commit()


@router.patch("/{cuenta_id}", response_model_exclude_none=True)
def editar_deuda(
    cuenta_id: UUID, datos: DeudaEditada, usuario: UsuarioActual, sesion: Sesion
) -> CuentaDeDeuda:
    """Cambia los datos propios de la `Deuda` o los atributos de su `Cuenta`.

    Lo que no se envía no cambia; los campos opcionales se quitan enviándolos en `null`.
    """
    cuenta, deuda = _deuda_propia(sesion, usuario, cuenta_id)
    for campo in datos.model_fields_set:
        if campo in CAMPOS_DE_CUENTA:
            setattr(cuenta, campo, getattr(datos, campo))
        else:
            setattr(deuda, campo, getattr(datos, campo))
    _validar_campos_de_tarjeta(deuda.tipo_deuda, deuda.dia_de_corte, deuda.cuota_de_manejo)
    sesion.commit()
    return _con_vencimientos(sesion, [cuenta], None)[0]


@router.delete("/{cuenta_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_deuda(cuenta_id: UUID, usuario: UsuarioActual, sesion: Sesion) -> None:
    """Elimina una `Deuda` del usuario, salvo que tenga `Movimiento`s o `Transferencia`s: 409."""
    cuenta, deuda = _deuda_propia(sesion, usuario, cuenta_id)
    sesion.delete(deuda)
    sesion.flush()
    sesion.delete(cuenta)
    try:
        sesion.commit()
    except IntegrityError as error:
        # Lo impide la base de datos: las claves foráneas hacia `cuenta` son RESTRICT.
        sesion.rollback()
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "No se puede eliminar una cuenta que tiene movimientos o transferencias",
        ) from error
