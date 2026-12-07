"""Pruebas unitarias de la máquina de estados del agente (C8, RF-04/RF-05).

No usan LLM, red ni base de datos: inyectan dobles de los puertos. Demuestran
que el flujo se detiene en la Confirmación humana y que no confirma nada.
"""

from __future__ import annotations

from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import UUID

import pytest

from financia.contexts.asistencia_ia.application.flujo import (
    EstadoFlujo,
    FlujoAsistente,
    PasoFlujo,
)
from financia.contexts.asistencia_ia.application.llm_contracts import (
    CampoFecha,
    CampoItems,
    CampoNit,
    CampoTexto,
    CampoValor,
    ExtraccionRealizada,
    ExtraccionSoportada,
    ResultadoPropuesta,
    SolicitudExtraccion,
)
from financia.contexts.asistencia_ia.application.ports import (
    GastoParaPropuesta,
    SaldoRubro,
)
from financia.contexts.asistencia_ia.domain.campo_extraido import CampoExtraido
from financia.contexts.asistencia_ia.domain.confianza import Confianza
from financia.shared.domain.dinero import Dinero
from financia.shared.domain.errors import (
    GastoConfirmadoInmutableError,
    LlmNoDisponibleError,
)
from financia.shared.domain.ids import nuevo_id

ORGANIZACION = UUID("11111111-1111-1111-1111-111111111111")
CONVENIO = UUID("22222222-2222-2222-2222-222222222222")
RUBRO = UUID("33333333-3333-3333-3333-333333333333")
GASTO = UUID("44444444-4444-4444-4444-444444444444")


def _gasto(valor: str = "500000.00") -> GastoParaPropuesta:
    return GastoParaPropuesta(
        id=GASTO,
        organizacion_id=ORGANIZACION,
        convenio_id=CONVENIO,
        rubro_id=RUBRO,
        valor=Dinero.desde(valor),
        estado="Propuesto",
        propuesta_id=None,
        soporte=SolicitudExtraccion(
            contenido=b"%PDF-1.4 soporte",
            content_type="application/pdf",
            nombre_archivo="factura.pdf",
        ),
    )


class _Gastos:
    def __init__(self, gasto: GastoParaPropuesta) -> None:
        self._gasto = gasto

    async def obtener(self, organizacion_id, gasto_id):
        return self._gasto

    async def vincular_propuesta(self, organizacion_id, gasto_id, propuesta_id):
        return None


class _Extraer:
    def __init__(self, error: Exception | None = None) -> None:
        self._error = error

    async def ejecutar(self, solicitud):
        if self._error is not None:
            raise self._error
        return ExtraccionRealizada(
            datos=ExtraccionSoportada(
                proveedor=CampoTexto(valor="Proveedor Demo", confianza=0.95),
                nit=CampoNit(valor="9001234566", confianza=0.98),
                fecha=CampoFecha(valor=date(2026, 6, 15), confianza=0.94),
                valor=CampoValor(valor=Decimal("500000.00"), confianza=0.99),
                items=CampoItems(valor=[], confianza=0.90),
            ),
            modelo="simulado-determinista",
            version_prompt="extraccion@1.0.0",
            prompt_hash="a" * 64,
        )


class _Proponer:
    async def ejecutar(self, *, organizacion_id, gasto_id, extraccion=None):
        campos = (
            CampoExtraido(
                campo="proveedor",
                valor="Proveedor Demo",
                confianza=Confianza.desde(0.95),
            ),
            CampoExtraido(
                campo="valor",
                valor="500000.00",
                confianza=Confianza.desde(0.99),
            ),
        )
        return ResultadoPropuesta(
            propuesta_id=nuevo_id(),
            gasto_id=gasto_id,
            modelo="simulado-determinista",
            version_prompt="extraccion@1.0.0",
            campos=campos,
            convenio_id=CONVENIO,
            convenio_nombre="Convenio de prueba",
            rubro_id=RUBRO,
            rubro_codigo="MAT",
            rubro_nombre="Materiales",
            saldo_resultante=Decimal("5500000.00"),
            desde_cache=False,
            emitida_at=datetime.now(UTC),
        )


class _Saldos:
    def __init__(self, saldo: str) -> None:
        self._saldo = saldo

    async def obtener(self, organizacion_id, convenio_id, rubro_id):
        return SaldoRubro(
            convenio_id=convenio_id,
            rubro_id=rubro_id,
            codigo="MAT",
            nombre="Materiales",
            tope=Dinero.desde("6000000.00"),
            ejecutado=Dinero.desde("500000.00"),
            saldo_disponible=Dinero.desde(self._saldo),
            ejecutado_administrativo=Dinero.cero(),
            limite_administrativo=Dinero.desde("600000.00"),
            vigencia_inicio=date(2026, 1, 1),
            vigencia_fin=date(2026, 12, 31),
            version=1,
        )


def _flujo(*, saldo: str = "5500000.00", error=None) -> FlujoAsistente:
    return FlujoAsistente(
        gastos=_Gastos(_gasto()),
        extraer=_Extraer(error=error),
        proponer=_Proponer(),
        saldos=_Saldos(saldo),
    )


@pytest.mark.rf("RF-05")
async def test_rf05_flujo_completo_espera_confirmacion_humana() -> None:
    resultado = await _flujo().ejecutar(
        organizacion_id=ORGANIZACION, gasto_id=GASTO
    )

    assert resultado.estado is EstadoFlujo.ESPERANDO_CONFIRMACION_HUMANA
    assert resultado.requiere_confirmacion_humana is True
    assert resultado.codigo is None
    assert resultado.propuesta is not None
    assert resultado.saldo is not None
    assert [paso.paso for paso in resultado.pasos] == [
        PasoFlujo.LEER_SOPORTE,
        PasoFlujo.EXTRAER,
        PasoFlujo.PROPONER_IMPUTACION,
        PasoFlujo.VERIFICAR_SALDO,
        PasoFlujo.PEDIR_CONFIRMACION_HUMANA,
    ]
    assert all(paso.estado.value == "Completado" for paso in resultado.pasos)


@pytest.mark.rf("RF-07")
async def test_rf07_flujo_bloquea_si_el_saldo_no_cubre_el_gasto() -> None:
    resultado = await _flujo(saldo="100000.00").ejecutar(
        organizacion_id=ORGANIZACION, gasto_id=GASTO
    )

    assert resultado.estado is EstadoFlujo.BLOQUEADO
    assert resultado.codigo == "SOBRE_EJECUCION"
    assert resultado.requiere_confirmacion_humana is False
    assert resultado.pasos[-1].estado.value == "Fallido"


@pytest.mark.nfr("NFR-06")
async def test_nfr06_flujo_degrada_sin_llm_y_no_bloquea_registro_manual() -> None:
    """Escenario: Degradación con aviso y registro manual disponible"""
    resultado = await _flujo(
        error=LlmNoDisponibleError("proveedor no disponible")
    ).ejecutar(organizacion_id=ORGANIZACION, gasto_id=GASTO)

    assert resultado.estado is EstadoFlujo.DEGRADADO
    assert resultado.codigo == "LLM_NO_DISPONIBLE"
    assert resultado.propuesta is None
    assert resultado.requiere_confirmacion_humana is False
    assert len(resultado.pasos) == 2


@pytest.mark.rf("RF-04")
async def test_rf04_flujo_no_llama_al_llm_si_el_gasto_no_es_propuesto() -> None:
    gasto = GastoParaPropuesta(
        id=GASTO,
        organizacion_id=ORGANIZACION,
        convenio_id=CONVENIO,
        rubro_id=RUBRO,
        valor=Dinero.desde("500000.00"),
        estado="Confirmado",
        propuesta_id=None,
        soporte=None,
    )
    flujo = FlujoAsistente(
        gastos=_Gastos(gasto),
        extraer=_Extraer(),
        proponer=_Proponer(),
        saldos=_Saldos("5500000.00"),
    )
    with pytest.raises(GastoConfirmadoInmutableError):
        await flujo.ejecutar(organizacion_id=ORGANIZACION, gasto_id=GASTO)
