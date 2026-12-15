"""Integración del Informe de ejecución para el donante (RF-11, C9).

Verifica el endpoint `POST /convenios/{convenioId}/informes`, el total igual a
la suma de líneas, el saldo a la fecha de corte, la exclusión de gastos
posteriores al corte, la inmutabilidad del PDF y que el archivo abre.
"""

from __future__ import annotations

import hashlib
from io import BytesIO
from pathlib import Path

import pytest
from pypdf import PdfReader

from tests.identidad import sembrar_identidad
from tests.integration.api_helpers import cabeceras, crear_donante, nit_valido

_FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "soportes"


async def _convenio_dos_rubros(cliente, headers, donante_id: str) -> dict:
    respuesta = await cliente.post(
        "/api/v1/convenios",
        headers=headers,
        json={
            "donanteId": donante_id,
            "nombre": "Convenio C9 Donante",
            "monto": "10000000.00",
            "vigenciaInicio": "2026-01-01",
            "vigenciaFin": "2026-12-31",
            "porcentajeAdministrativo": 0.1,
            "rubros": [
                {"codigo": "MAT", "nombre": "Materiales", "tope": "6000000.00"},
                {"codigo": "TRA", "nombre": "Transporte", "tope": "4000000.00"},
            ],
        },
    )
    assert respuesta.status_code == 201, respuesta.text
    return respuesta.json()


async def _gasto_confirmado(
    cliente,
    headers,
    convenio: dict,
    rubro_id: str,
    valor: str,
    fecha: str,
) -> dict:
    respuesta = await cliente.post(
        "/api/v1/soportes",
        headers=headers,
        data={
            "convenioId": convenio["id"],
            "rubroId": rubro_id,
            "valor": valor,
            "fechaSoporte": fecha,
            "proveedorNombre": "Proveedor C9",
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
        json={"rubroId": rubro_id},
    )
    assert confirmacion.status_code == 200, confirmacion.text
    return gasto


@pytest.mark.rf("RF-11")
async def test_c9_informe_total_saldo_inmutabilidad_y_pdf_abre(
    cliente_api, fabrica_sesiones
) -> None:
    headers = cabeceras(*await sembrar_identidad(fabrica_sesiones))
    donante = await crear_donante(
        cliente_api,
        headers,
        razon_social="Donante C9",
    )
    convenio = await _convenio_dos_rubros(
        cliente_api, headers, donante["id"]
    )
    rubros = {rubro["codigo"]: rubro for rubro in convenio["rubros"]}

    await _gasto_confirmado(
        cliente_api,
        headers,
        convenio,
        rubros["MAT"]["id"],
        "500000.00",
        "2026-06-15",
    )
    await _gasto_confirmado(
        cliente_api,
        headers,
        convenio,
        rubros["TRA"]["id"],
        "300000.00",
        "2026-07-20",
    )
    # Confirmado después de la fecha de corte: no debe entrar al informe.
    await _gasto_confirmado(
        cliente_api,
        headers,
        convenio,
        rubros["MAT"]["id"],
        "200000.00",
        "2026-12-15",
    )

    creacion = await cliente_api.post(
        f"/api/v1/convenios/{convenio['id']}/informes",
        headers={**headers, "Idempotency-Key": "c9-informe-001"},
        json={"fechaCorte": "2026-11-30"},
    )
    assert creacion.status_code == 201, creacion.text
    informe = creacion.json()

    assert informe["convenioId"] == convenio["id"]
    assert informe["estado"] == "Emitido"
    assert len(informe["lineas"]) == 2
    suma = sum(float(linea["valor"]) for linea in informe["lineas"])
    assert float(informe["total"]) == pytest.approx(suma)
    assert informe["total"] == "800000.00"

    saldos = {saldo["codigo"]: saldo for saldo in informe["saldos"]}
    assert saldos["MAT"]["tope"] == "6000000.00"
    assert saldos["MAT"]["ejecutadoHastaCorte"] == "500000.00"
    assert saldos["MAT"]["saldoDisponible"] == "5500000.00"
    assert saldos["TRA"]["ejecutadoHastaCorte"] == "300000.00"
    assert saldos["TRA"]["saldoDisponible"] == "3700000.00"

    pdf = await cliente_api.get(
        f"/api/v1/informes/{informe['id']}/pdf", headers=headers
    )
    assert pdf.status_code == 200
    assert pdf.content.startswith(b"%PDF")
    assert hashlib.sha256(pdf.content).hexdigest() == informe["hashPdf"]
    assert pdf.headers["X-Informe-Hash-Sha256"] == informe["hashPdf"]

    lector = PdfReader(BytesIO(pdf.content))
    assert len(lector.pages) > 0
    texto = "\n".join(pagina.extract_text() or "" for pagina in lector.pages)
    assert "Convenio C9 Donante" in texto
    assert "Donante C9" in texto
    assert "MAT - Materiales" in texto
    assert "TRA - Transporte" in texto
    assert "800.000,00" in texto
    assert "5.500.000,00" in texto
    assert "Gastos administrativos" in texto
    assert "Hash del contenido (SHA-256)" in texto

    repetido = await cliente_api.post(
        f"/api/v1/convenios/{convenio['id']}/informes",
        headers=headers,
        json={"fechaCorte": "2026-11-30"},
    )
    assert repetido.status_code == 200
    assert repetido.json()["id"] == informe["id"]
    assert repetido.json()["hashPdf"] == informe["hashPdf"]

    segunda_descarga = await cliente_api.get(
        f"/api/v1/informes/{informe['id']}/pdf", headers=headers
    )
    assert segunda_descarga.status_code == 200
    assert segunda_descarga.content == pdf.content
