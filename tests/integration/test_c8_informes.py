"""Integración del Informe de ejecución (RF-11) que consume la tool MCP."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.identidad import sembrar_identidad
from tests.integration.api_helpers import (
    cabeceras,
    crear_convenio,
    crear_donante,
    nit_valido,
)

_FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "soportes"


async def _gasto_confirmado(cliente, headers, convenio, rubro, valor):
    respuesta = await cliente.post(
        "/api/v1/soportes",
        headers=headers,
        data={
            "convenioId": convenio["id"],
            "rubroId": rubro["id"],
            "valor": valor,
            "fechaSoporte": "2026-06-15",
            "proveedorNombre": "Proveedor de prueba",
            "proveedorNit": nit_valido("830114539"),
            "esAdministrativo": "false",
        },
        files={
            "soporte": (
                "factura-materiales.pdf",
                (_FIXTURES / "factura-materiales.pdf").read_bytes(),
                "application/pdf",
            )
        },
    )
    assert respuesta.status_code == 201, respuesta.text
    gasto = respuesta.json()
    confirmacion = await cliente.post(
        f"/api/v1/gastos/{gasto['id']}/confirmacion",
        headers=headers,
        json={"rubroId": rubro["id"]},
    )
    assert confirmacion.status_code == 200, confirmacion.text
    return gasto


@pytest.mark.rf("RF-11")
async def test_rf11_informe_total_lineas_saldos_y_pdf_inmutable(
    cliente_api, fabrica_sesiones
) -> None:
    """Escenario: Generar informe de ejecución por convenio y fecha de corte"""
    headers = cabeceras(*await sembrar_identidad(fabrica_sesiones))
    donante = await crear_donante(cliente_api, headers)
    convenio = await crear_convenio(
        cliente_api,
        headers,
        donante_id=donante["id"],
        monto="6000000.00",
        tope="6000000.00",
    )
    rubro = convenio["rubros"][0]
    gasto = await _gasto_confirmado(
        cliente_api, headers, convenio, rubro, "500000.00"
    )

    creacion = await cliente_api.post(
        "/api/v1/informes",
        headers={**headers, "Idempotency-Key": "rf11-informe-001"},
        json={
            "convenioId": convenio["id"],
            "fechaCorte": "2026-11-30",
        },
    )

    assert creacion.status_code == 201, creacion.text
    informe = creacion.json()
    assert informe["convenioId"] == convenio["id"]
    assert informe["estado"] == "Emitido"
    assert informe["total"] == "500000.00"
    assert len(informe["lineas"]) == 1
    assert informe["lineas"][0]["gastoId"] == gasto["id"]
    assert informe["lineas"][0]["valor"] == "500000.00"
    assert informe["saldos"][0]["rubroId"] == rubro["id"]
    assert informe["saldos"][0]["ejecutadoHastaCorte"] == "500000.00"
    assert informe["saldos"][0]["saldoDisponible"] == "5500000.00"
    assert len(informe["hashPdf"]) == 64

    pdf = await cliente_api.get(
        f"/api/v1/informes/{informe['id']}/pdf", headers=headers
    )
    assert pdf.status_code == 200
    assert pdf.content.startswith(b"%PDF")
    assert pdf.headers["X-Informe-Hash-Sha256"] == informe["hashPdf"]

    repetido = await cliente_api.post(
        "/api/v1/informes",
        headers=headers,
        json={
            "convenioId": convenio["id"],
            "fechaCorte": "2026-11-30",
        },
    )
    assert repetido.status_code == 200
    assert repetido.json()["id"] == informe["id"]
