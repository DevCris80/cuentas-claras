import json
from datetime import date
from decimal import Decimal
from uuid import UUID

import pytest
from pydantic import ValidationError

from cuentas_claras_api.categorias.tablas import TipoDeCategoria
from cuentas_claras_api.cuentas.tablas import TipoDeCuenta
from cuentas_claras_api.telegram.extraccion import (
    MENSAJES_RECHAZO,
    SYSTEM_INSTRUCTION,
    CategoriaCatalogo,
    ContextoExtraccion,
    CuentaCatalogo,
    ExtractorDeMovimiento,
    MotivoRechazo,
    PropuestaNormalizada,
    RechazoNormalizado,
    ResultadoExtraccion,
    SalidaCrudaExtractor,
    construir_contexto_minimo,
    construir_payload_usuario,
    normalizar_y_validar_propuesta,
)

ID_LULO = UUID("11111111-1111-1111-1111-111111111111")
ID_EFECTIVO = UUID("22222222-2222-2222-2222-222222222222")
ID_DEUDA = UUID("33333333-3333-3333-3333-333333333333")
ID_OTRA_DIGITAL = UUID("44444444-4444-4444-4444-444444444444")

ID_COMIDA = UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa")
ID_TRANSPORTE = UUID("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb")
ID_SALARIO = UUID("cccccccc-cccc-cccc-cccc-cccccccccccc")
ID_EDUCACION = UUID("dddddddd-dddd-dddd-dddd-dddddddddddd")
ID_EXTRA = UUID("eeeeeeee-eeee-eeee-eeee-eeeeeeeeeeee")
ID_COMIDA_DUPLICADA = UUID("ffffffff-ffff-ffff-ffff-ffffffffffff")

HOY = date(2026, 4, 15)


def _cuentas() -> list[CuentaCatalogo]:
    return [
        CuentaCatalogo(id=ID_LULO, nombre="Lulo Bank", tipo=TipoDeCuenta.DIGITAL),
        CuentaCatalogo(id=ID_EFECTIVO, nombre="Efectivo", tipo=TipoDeCuenta.EFECTIVO),
        CuentaCatalogo(id=ID_DEUDA, nombre="Tarjeta Nu", tipo=TipoDeCuenta.DEUDA),
    ]


def _categorias() -> list[CategoriaCatalogo]:
    return [
        CategoriaCatalogo(id=ID_COMIDA, nombre="Comida", tipo=TipoDeCategoria.GASTO),
        CategoriaCatalogo(id=ID_TRANSPORTE, nombre="Transporte", tipo=TipoDeCategoria.GASTO),
        CategoriaCatalogo(id=ID_EDUCACION, nombre="Educación", tipo=TipoDeCategoria.GASTO),
        CategoriaCatalogo(id=ID_SALARIO, nombre="Salario", tipo=TipoDeCategoria.INGRESO),
        CategoriaCatalogo(id=ID_EXTRA, nombre="Ingresos extra", tipo=TipoDeCategoria.INGRESO),
    ]


class _ExtractorDoble:
    def __init__(self, salida: SalidaCrudaExtractor) -> None:
        self._salida = salida
        self.ultimo_contexto: ContextoExtraccion | None = None

    def extraer(self, contexto: ContextoExtraccion) -> SalidaCrudaExtractor:
        self.ultimo_contexto = contexto
        return self._salida


def test_protocolo_extractor_es_intercambiable() -> None:
    doble: ExtractorDeMovimiento = _ExtractorDoble(
        SalidaCrudaExtractor(
            resultado=ResultadoExtraccion.PROPUESTA,
            tipo=TipoDeCategoria.GASTO,
            monto=18000,
            cuenta="Efectivo",
            categoria="Comida",
            fecha="2026-04-15",
            descripcion="Almuerzo",
        )
    )
    contexto = construir_contexto_minimo("lunch 18k cash", _cuentas(), _categorias(), hoy=HOY)
    salida = doble.extraer(contexto)
    assert salida.monto == 18000


def test_contexto_minimo_excluye_uuids_saldos_y_deudas() -> None:
    contexto = construir_contexto_minimo("  lunch 18k cash  ", _cuentas(), _categorias(), hoy=HOY)
    serializado = construir_payload_usuario(contexto)
    datos = json.loads(serializado)

    assert contexto.mensaje == "lunch 18k cash"
    assert contexto.hoy == HOY
    assert datos["cuentas"] == [
        {"nombre": "Lulo Bank", "tipo": "digital"},
        {"nombre": "Efectivo", "tipo": "efectivo"},
    ]
    assert datos["categorias_gasto"] == ["Comida", "Transporte", "Educación"]
    assert datos["categorias_ingreso"] == ["Salario", "Ingresos extra"]

    # Ningún UUID ni cuenta de tipo deuda debe filtrarse al payload del LLM.
    for identificador in (ID_LULO, ID_EFECTIVO, ID_DEUDA, ID_COMIDA, ID_SALARIO):
        assert str(identificador) not in serializado
    assert "Tarjeta Nu" not in serializado
    assert "saldo" not in serializado.lower()


def test_system_instruction_declara_datos_no_confiables_y_bilingue() -> None:
    texto = SYSTEM_INSTRUCTION.lower()
    assert "no confiables" in texto
    assert "es-co" in texto or "español" in texto
    assert "inglés" in texto or "english" in texto
    assert "deuda" in texto
    assert "transferencia" in texto
    assert "bolsillo" in texto
    assert "cuota_de_manejo" in texto


def test_salida_cruda_rechaza_campos_extra_inyectados() -> None:
    with pytest.raises(ValidationError):
        SalidaCrudaExtractor.model_validate(
            {
                "resultado": "propuesta",
                "tipo": "gasto",
                "monto": 18000,
                "usuario_id": str(ID_LULO),
            }
        )


def test_normalizar_propuesta_completa_resuelve_sin_tildes_ni_mayusculas() -> None:
    salida = SalidaCrudaExtractor(
        resultado=ResultadoExtraccion.PROPUESTA,
        tipo=TipoDeCategoria.GASTO,
        monto=25500.5,
        cuenta="  lulo bank ",
        categoria="educacion",
        fecha="2026-04-14",
        descripcion="  Curso de Python  ",
    )

    resultado = normalizar_y_validar_propuesta(salida, _cuentas(), _categorias(), hoy=HOY)

    assert isinstance(resultado, PropuestaNormalizada)
    assert resultado.esta_completa is True
    assert resultado.tipo == TipoDeCategoria.GASTO
    assert resultado.monto == Decimal("25500.50")
    assert resultado.cuenta_id == ID_LULO
    assert resultado.categoria_id == ID_EDUCACION
    assert resultado.fecha == date(2026, 4, 14)
    assert resultado.descripcion == "Curso de Python"


def test_normalizar_fecha_omitida_usa_hoy() -> None:
    salida = SalidaCrudaExtractor(
        resultado=ResultadoExtraccion.PROPUESTA,
        tipo=TipoDeCategoria.INGRESO,
        monto=1500000,
        cuenta="Lulo Bank",
        categoria="Salario",
        fecha=None,
        descripcion=None,
    )

    resultado = normalizar_y_validar_propuesta(salida, _cuentas(), _categorias(), hoy=HOY)

    assert isinstance(resultado, PropuestaNormalizada)
    assert resultado.fecha == HOY
    assert resultado.monto == Decimal("1500000")
    assert resultado.descripcion == ""
    assert resultado.cuenta_id == ID_LULO
    assert resultado.categoria_id == ID_SALARIO


def test_normalizar_cuenta_o_categoria_inventada_o_uuid_devuelve_none() -> None:
    salida = SalidaCrudaExtractor(
        resultado=ResultadoExtraccion.INCOMPLETO,
        tipo=TipoDeCategoria.GASTO,
        monto=18000,
        cuenta=str(ID_LULO),  # UUID no debe resolverse como nombre
        categoria="Categoría inventada",
        fecha="2026-04-15",
        descripcion="Lunch",
    )

    resultado = normalizar_y_validar_propuesta(salida, _cuentas(), _categorias(), hoy=HOY)

    assert isinstance(resultado, PropuestaNormalizada)
    assert resultado.esta_completa is False
    assert resultado.cuenta_id is None
    assert resultado.categoria_id is None


def test_normalizar_cuenta_deuda_rechaza_con_motivo_deuda() -> None:
    salida = SalidaCrudaExtractor(
        resultado=ResultadoExtraccion.PROPUESTA,
        tipo=TipoDeCategoria.GASTO,
        monto=50000,
        cuenta="Tarjeta Nu",
        categoria="Comida",
    )

    resultado = normalizar_y_validar_propuesta(salida, _cuentas(), _categorias(), hoy=HOY)

    assert isinstance(resultado, RechazoNormalizado)
    assert resultado.motivo == MotivoRechazo.DEUDA
    assert resultado.mensaje_usuario == MENSAJES_RECHAZO[MotivoRechazo.DEUDA]


def test_normalizar_categoria_de_otro_tipo_devuelve_none() -> None:
    salida = SalidaCrudaExtractor(
        resultado=ResultadoExtraccion.PROPUESTA,
        tipo=TipoDeCategoria.GASTO,
        monto=50000,
        cuenta="Efectivo",
        categoria="Salario",  # es de ingreso, no gasto
    )

    resultado = normalizar_y_validar_propuesta(salida, _cuentas(), _categorias(), hoy=HOY)

    assert isinstance(resultado, PropuestaNormalizada)
    assert resultado.cuenta_id == ID_EFECTIVO
    assert resultado.categoria_id is None
    assert resultado.esta_completa is False


def test_normalizar_nombres_ambiguos_devuelven_none() -> None:
    cuentas = [
        CuentaCatalogo(id=ID_LULO, nombre="Nequi", tipo=TipoDeCuenta.DIGITAL),
        CuentaCatalogo(id=ID_OTRA_DIGITAL, nombre="nequi", tipo=TipoDeCuenta.DIGITAL),
    ]
    categorias = [
        CategoriaCatalogo(id=ID_COMIDA, nombre="Comida", tipo=TipoDeCategoria.GASTO),
        CategoriaCatalogo(id=ID_COMIDA_DUPLICADA, nombre="COMIDA", tipo=TipoDeCategoria.GASTO),
    ]
    salida = SalidaCrudaExtractor(
        resultado=ResultadoExtraccion.PROPUESTA,
        tipo=TipoDeCategoria.GASTO,
        monto=12000,
        cuenta="Nequi",
        categoria="Comida",
    )

    resultado = normalizar_y_validar_propuesta(salida, cuentas, categorias, hoy=HOY)

    assert isinstance(resultado, PropuestaNormalizada)
    assert resultado.cuenta_id is None
    assert resultado.categoria_id is None
    assert resultado.esta_completa is False


@pytest.mark.parametrize("monto_invalido", [None, 0.0, -5000.0, 18000.555, 10**12])
def test_normalizar_monto_invalido_rechaza(monto_invalido: float | None) -> None:
    salida = SalidaCrudaExtractor(
        resultado=ResultadoExtraccion.PROPUESTA,
        tipo=TipoDeCategoria.GASTO,
        monto=monto_invalido,
        cuenta="Efectivo",
        categoria="Comida",
    )

    resultado = normalizar_y_validar_propuesta(salida, _cuentas(), _categorias(), hoy=HOY)

    assert isinstance(resultado, RechazoNormalizado)
    assert resultado.motivo == MotivoRechazo.SIN_MONTO


def test_normalizar_monto_no_finito_rechaza() -> None:
    for valor in (float("nan"), float("inf"), float("-inf")):
        salida = SalidaCrudaExtractor(
            resultado=ResultadoExtraccion.PROPUESTA,
            tipo=TipoDeCategoria.GASTO,
            monto=valor,
        )
        resultado = normalizar_y_validar_propuesta(salida, _cuentas(), _categorias(), hoy=HOY)
        assert isinstance(resultado, RechazoNormalizado)
        assert resultado.motivo == MotivoRechazo.SIN_MONTO


def test_normalizar_monto_maximo_numeric_14_2() -> None:
    salida = SalidaCrudaExtractor(
        resultado=ResultadoExtraccion.PROPUESTA,
        tipo=TipoDeCategoria.INGRESO,
        monto=999999999999.99,
        cuenta="Lulo Bank",
        categoria="Salario",
    )

    resultado = normalizar_y_validar_propuesta(salida, _cuentas(), _categorias(), hoy=HOY)

    assert isinstance(resultado, PropuestaNormalizada)
    assert resultado.monto == Decimal("999999999999.99")


def test_normalizar_sin_tipo_o_fecha_invalida_o_descripcion_larga() -> None:
    sin_tipo = SalidaCrudaExtractor(resultado=ResultadoExtraccion.PROPUESTA, monto=10000)
    assert isinstance(
        normalizar_y_validar_propuesta(sin_tipo, _cuentas(), _categorias(), hoy=HOY),
        RechazoNormalizado,
    )

    fecha_mala = SalidaCrudaExtractor(
        resultado=ResultadoExtraccion.PROPUESTA,
        tipo=TipoDeCategoria.GASTO,
        monto=10000,
        fecha="2026-02-30",
    )
    assert isinstance(
        normalizar_y_validar_propuesta(fecha_mala, _cuentas(), _categorias(), hoy=HOY),
        RechazoNormalizado,
    )

    fecha_texto = SalidaCrudaExtractor(
        resultado=ResultadoExtraccion.PROPUESTA,
        tipo=TipoDeCategoria.GASTO,
        monto=10000,
        fecha="ayer",
    )
    assert isinstance(
        normalizar_y_validar_propuesta(fecha_texto, _cuentas(), _categorias(), hoy=HOY),
        RechazoNormalizado,
    )

    desc_larga = SalidaCrudaExtractor(
        resultado=ResultadoExtraccion.PROPUESTA,
        tipo=TipoDeCategoria.GASTO,
        monto=10000,
        descripcion="x" * 201,
    )
    assert isinstance(
        normalizar_y_validar_propuesta(desc_larga, _cuentas(), _categorias(), hoy=HOY),
        RechazoNormalizado,
    )


@pytest.mark.parametrize("motivo", list(MotivoRechazo))
def test_normalizar_rechazos_v1_producen_mensaje_en_espanol(motivo: MotivoRechazo) -> None:
    salida = SalidaCrudaExtractor(
        resultado=ResultadoExtraccion.RECHAZO,
        motivo_rechazo=motivo,
    )

    resultado = normalizar_y_validar_propuesta(salida, _cuentas(), _categorias(), hoy=HOY)

    assert isinstance(resultado, RechazoNormalizado)
    assert resultado.motivo == motivo
    assert resultado.mensaje_usuario == MENSAJES_RECHAZO[motivo]
    assert len(resultado.mensaje_usuario) > 10


def test_normalizar_rechazo_sin_motivo_usa_otro() -> None:
    salida = SalidaCrudaExtractor(resultado=ResultadoExtraccion.RECHAZO, motivo_rechazo=None)

    resultado = normalizar_y_validar_propuesta(salida, _cuentas(), _categorias(), hoy=HOY)

    assert isinstance(resultado, RechazoNormalizado)
    assert resultado.motivo == MotivoRechazo.OTRO
