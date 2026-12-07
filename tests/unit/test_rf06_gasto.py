"""Pruebas de confirmación humana del Gasto (RF-06, INV-GAS-01)."""

from __future__ import annotations

import hashlib
from dataclasses import FrozenInstanceError
from datetime import date
from uuid import uuid4

import pytest

from financia.contexts.ejecucion_gastos.domain.dinero import Dinero
from financia.contexts.ejecucion_gastos.domain.gasto import Gasto
from financia.contexts.ejecucion_gastos.domain.imputacion import Imputacion
from financia.contexts.ejecucion_gastos.domain.soporte import (
    DocumentoSoporte,
    Proveedor,
)
from financia.shared.domain.errors import (
    SolicitudInvalidaError,
    SoporteInvalidoError,
)
from financia.shared.domain.nit import NIT


def _soporte() -> DocumentoSoporte:
    contenido = b"%PDF-1.4 soporte"
    return DocumentoSoporte(
        nombre_archivo="factura.pdf",
        content_type="application/pdf",
        tamano_bytes=len(contenido),
        hash_sha256=hashlib.sha256(contenido).hexdigest(),
        contenido=contenido,
    )


def _gasto(convenio_id=None) -> Gasto:
    return Gasto(
        id=uuid4(),
        organizacion_id=uuid4(),
        convenio_id=convenio_id or uuid4(),
        valor=Dinero.desde("500000.00"),
        fecha_soporte=date(2026, 6, 1),
        proveedor=Proveedor(
            nombre="Proveedor de prueba",
            nit=NIT.desde("830.114.539-5"),
        ),
        creado_por=uuid4(),
    )


@pytest.mark.rf("RF-06")
def test_rf06_confirmar_exige_soporte() -> None:
    gasto = _gasto()
    gasto.asignar_imputacion(
        Imputacion(convenio_id=gasto.convenio_id, rubro_codigo="MAT")
    )

    with pytest.raises(SoporteInvalidoError):
        gasto.confirmar(uuid4())


@pytest.mark.rf("RF-06")
def test_rf06_confirmar_exige_imputacion() -> None:
    gasto = _gasto()
    gasto.adjuntar_soporte(_soporte())

    with pytest.raises(SolicitudInvalidaError):
        gasto.confirmar(uuid4())


@pytest.mark.rf("RF-06")
def test_rf06_confirmacion_emite_evento_inmutable() -> None:
    confirmado_por = uuid4()
    gasto = _gasto()
    gasto.asignar_imputacion(
        Imputacion(convenio_id=gasto.convenio_id, rubro_codigo="MAT")
    )
    gasto.adjuntar_soporte(_soporte())

    evento = gasto.confirmar(confirmado_por)

    assert gasto.esta_confirmado
    assert evento.gasto_id == gasto.id
    assert evento.valor == "500000.00"
    with pytest.raises(FrozenInstanceError):
        evento.valor = "0.00"  # type: ignore[misc]
