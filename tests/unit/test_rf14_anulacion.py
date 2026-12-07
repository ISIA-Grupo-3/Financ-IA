"""Pruebas de anulación y liberación de saldo (RF-14, INV-GAS-02)."""

from __future__ import annotations

import hashlib
from datetime import date
from decimal import Decimal
from uuid import UUID, uuid4

import pytest

from financia.contexts.ejecucion_gastos.domain.dinero import Dinero
from financia.contexts.ejecucion_gastos.domain.estado_gasto import EstadoGasto
from financia.contexts.ejecucion_gastos.domain.gasto import Gasto
from financia.contexts.ejecucion_gastos.domain.imputacion import Imputacion
from financia.contexts.ejecucion_gastos.domain.soporte import (
    DocumentoSoporte,
    Proveedor,
)
from financia.contexts.gestion_fondos.domain.convenio import Convenio
from financia.contexts.gestion_fondos.domain.periodo_vigencia import (
    PeriodoVigencia,
)
from financia.contexts.gestion_fondos.domain.rubro import Rubro
from financia.shared.domain.errors import GastoConfirmadoInmutableError
from financia.shared.domain.nit import NIT


def _soporte() -> DocumentoSoporte:
    contenido = b"JPG de prueba"
    return DocumentoSoporte(
        nombre_archivo="recibo.jpg",
        content_type="image/jpeg",
        tamano_bytes=len(contenido),
        hash_sha256=hashlib.sha256(contenido).hexdigest(),
        contenido=contenido,
    )


def _escenario() -> tuple[Convenio, Gasto, Rubro, UUID]:
    usuario = uuid4()
    convenio_id = uuid4()
    rubro = Rubro(
        id=uuid4(),
        convenio_id=convenio_id,
        codigo="MAT",
        nombre="Materiales",
        tope=Dinero.desde("6000000.00"),
    )
    convenio = Convenio(
        id=convenio_id,
        organizacion_id=uuid4(),
        donante_id=uuid4(),
        nombre="Convenio de anulación",
        monto=Dinero.desde("6000000.00"),
        vigencia=PeriodoVigencia(
            inicio=date(2026, 1, 1), fin=date(2026, 12, 31)
        ),
        creado_por=usuario,
        porcentaje_administrativo=Decimal("0.1000"),
        rubros=[rubro],
    )
    gasto = Gasto(
        id=uuid4(),
        organizacion_id=convenio.organizacion_id,
        convenio_id=convenio.id,
        valor=Dinero.desde("500000.00"),
        fecha_soporte=date(2026, 6, 1),
        proveedor=Proveedor(
            nombre="Proveedor de prueba",
            nit=NIT.desde("830.114.539-5"),
        ),
        creado_por=usuario,
    )
    gasto.asignar_imputacion(
        Imputacion(convenio_id=convenio.id, rubro_codigo="MAT"),
        rubro_id=rubro.id,
    )
    gasto.adjuntar_soporte(_soporte())
    gasto.confirmar(usuario)
    convenio.registrar_ejecucion(rubro, gasto.valor, gasto.fecha_soporte)
    return convenio, gasto, rubro, usuario


@pytest.mark.rf("RF-14")
def test_rf14_anulacion_con_motivo_libera_saldo() -> None:
    """Escenario: Anular gasto confirmado con motivo y liberar saldo"""
    convenio, gasto, rubro, usuario = _escenario()
    assert rubro.saldo_disponible == Dinero.desde("5500000.00")

    evento = gasto.anular("Soporte duplicado", usuario)
    convenio.liberar_ejecucion(rubro, gasto.valor)

    assert gasto.estado is EstadoGasto.ANULADO
    assert gasto.motivo_anulacion == "Soporte duplicado"
    assert rubro.saldo_disponible == Dinero.desde("6000000.00")
    assert evento.valor == "500000.00"


@pytest.mark.rf("RF-14")
def test_rf14_anulacion_exige_motivo_no_vacio() -> None:
    _, gasto, _, usuario = _escenario()

    with pytest.raises(ValueError, match="motivo"):
        gasto.anular("   ", usuario)


@pytest.mark.rf("RF-14")
def test_rf14_gasto_confirmado_no_se_edita() -> None:
    """Escenario: Un gasto confirmado no se edita, solo se anula"""
    _, gasto, _, _usuario = _escenario()

    with pytest.raises(GastoConfirmadoInmutableError):
        gasto.actualizar(valor=Dinero.desde("1.00"))


@pytest.mark.rf("RF-14")
def test_rf14_gasto_anulado_es_terminal() -> None:
    _, gasto, _, usuario = _escenario()
    gasto.anular("Anulación válida", usuario)

    with pytest.raises(GastoConfirmadoInmutableError):
        gasto.anular("Segunda anulación", usuario)
