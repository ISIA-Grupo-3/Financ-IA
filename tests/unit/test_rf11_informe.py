"""Pruebas del Informe de ejecución (RF-11, INV-INF-01)."""

from __future__ import annotations

import hashlib
from dataclasses import FrozenInstanceError
from datetime import date
from uuid import uuid4

import pytest

from financia.contexts.rendicion_cuentas.domain.dinero import Dinero
from financia.contexts.rendicion_cuentas.domain.informe_ejecucion import (
    InformeEjecucion,
)
from financia.contexts.rendicion_cuentas.domain.linea_informe import LineaInforme
from financia.shared.domain.nit import NIT

_HASH = hashlib.sha256(b"pdf").hexdigest()


def _linea(valor: str = "500000.00") -> LineaInforme:
    return LineaInforme(
        id=uuid4(),
        gasto_id=uuid4(),
        rubro_id=uuid4(),
        fecha_soporte=date(2026, 6, 1),
        valor=Dinero.desde(valor),
        proveedor_nombre="Proveedor de prueba",
        proveedor_nit=NIT.desde("830.114.539-5"),
        soporte_id=uuid4(),
        soporte_nombre_archivo="factura.pdf",
        soporte_hash_sha256=hashlib.sha256(b"soporte").hexdigest(),
    )


@pytest.mark.rf("RF-11")
def test_rf11_total_es_la_suma_de_lineas_y_el_informe_es_inmutable() -> None:
    """Escenario: Un informe emitido es inmutable"""
    informe = InformeEjecucion.emitir(
        organizacion_id=uuid4(),
        convenio_id=uuid4(),
        fecha_corte=date(2026, 12, 31),
        lineas=[_linea("500000.00"), _linea("250000.00")],
        hash_pdf=_HASH,
        pdf=b"%PDF-1.4 informe",
        creado_por=uuid4(),
    )

    assert informe.total == Dinero.desde("750000.00")
    with pytest.raises(FrozenInstanceError):
        informe.total = Dinero.cero()  # type: ignore[misc]


@pytest.mark.rf("RF-11")
def test_rf11_linea_posterior_al_corte_es_rechazada() -> None:
    with pytest.raises(ValueError, match="posterior"):
        InformeEjecucion.emitir(
            organizacion_id=uuid4(),
            convenio_id=uuid4(),
            fecha_corte=date(2026, 5, 31),
            lineas=[_linea()],
            hash_pdf=_HASH,
            pdf=b"%PDF-1.4 informe",
            creado_por=uuid4(),
        )
