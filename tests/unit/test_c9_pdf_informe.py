"""Pruebas del PDF del Informe de ejecución (RF-11, C9).

Verifican que el PDF abre, tiene al menos una página y contiene el encabezado
del donante, los totales por rubro, el saldo, el porcentaje administrativo y la
huella del contenido.
"""

from __future__ import annotations

import hashlib
from datetime import UTC, date, datetime
from decimal import Decimal
from io import BytesIO
from uuid import uuid4

import pytest
from pypdf import PdfReader

from financia.contexts.rendicion_cuentas.application.ports import SaldoFuente
from financia.contexts.rendicion_cuentas.domain.dinero import Dinero
from financia.contexts.rendicion_cuentas.domain.linea_informe import LineaInforme
from financia.contexts.rendicion_cuentas.infrastructure.pdf import (
    ReportLabPdfInforme,
)
from financia.shared.domain.nit import NIT


def _texto(pdf: bytes) -> str:
    lector = PdfReader(BytesIO(pdf))
    assert len(lector.pages) > 0
    return "\n".join(pagina.extract_text() or "" for pagina in lector.pages)


@pytest.mark.rf("RF-11")
def test_rf11_pdf_abre_con_encabezado_totales_saldos_y_hash() -> None:
    rubro_id = uuid4()
    linea = LineaInforme(
        id=uuid4(),
        gasto_id=uuid4(),
        rubro_id=rubro_id,
        fecha_soporte=date(2026, 6, 15),
        valor=Dinero.desde("500000.00"),
        proveedor_nombre="Proveedor Demo S.A.S.",
        proveedor_nit=NIT.desde("830.114.539-5"),
        soporte_id=uuid4(),
        soporte_nombre_archivo="factura-materiales.pdf",
        soporte_hash_sha256=hashlib.sha256(b"soporte").hexdigest(),
    )
    saldo = SaldoFuente(
        rubro_id=rubro_id,
        codigo="MAT",
        nombre="Materiales",
        tope=Dinero.desde("6000000.00"),
        ejecutado_hasta_corte=Dinero.desde("500000.00"),
        saldo_disponible=Dinero.desde("5500000.00"),
    )
    hash_contenido = hashlib.sha256(b"contenido").hexdigest()
    pdf = ReportLabPdfInforme().generar(
        informe_id=uuid4(),
        organizacion_id=uuid4(),
        convenio_id=uuid4(),
        convenio_nombre="Convenio Semilla 2026",
        esal_nombre="Fundación Semilla Digital",
        donante_nombre="Fundación Aliada Uno",
        donante_nit=NIT.desde("900.123.456-6"),
        convenio_monto=Dinero.desde("6000000.00"),
        porcentaje_administrativo=Decimal("0.1000"),
        ejecutado_administrativo=Dinero.desde("500000.00"),
        fecha_corte=date(2026, 11, 30),
        emitido_at=datetime(2026, 12, 7, 10, 0, tzinfo=UTC),
        hash_contenido=hash_contenido,
        lineas=(linea,),
        saldos=(saldo,),
        total=Dinero.desde("500000.00"),
    )

    assert pdf.startswith(b"%PDF")
    texto = _texto(pdf)
    assert "Fundación Semilla Digital" in texto
    assert "Convenio Semilla 2026" in texto
    assert "Fundación Aliada Uno" in texto
    assert "900123456-6" in texto
    assert "MAT - Materiales" in texto
    assert "factura-materiales.pdf" in texto
    assert "500.000,00" in texto
    assert "5.500.000,00" in texto
    assert "6.000.000,00" in texto
    assert "10,00 %" in texto
    assert hash_contenido in texto
    assert "2026-12-07" in texto
    assert len(PdfReader(BytesIO(pdf)).pages) >= 1
