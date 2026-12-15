"""V2 (parámetros) — Manipulación de entradas y límites (SEG-07).

Pruebas negativas contra OWASP A03/API4: parámetros desbordados, valores
negativos y fechas fuera de contrato deben producir errores 4xx controlados,
sin trazas ni detalles internos. No se reimplementan validadores: se ataca la
API endurecida y se verifica el contrato de error.
"""

from __future__ import annotations

from uuid import uuid4

import pytest
from httpx import AsyncClient

from tests.integration.api_helpers import (
    crear_convenio,
    crear_donante,
    crear_gasto,
    nit_valido,
)
from tests.security.conftest import Tenant


def _sin_fuga(texto: str) -> None:
    for marca in ("Traceback", "psycopg", "asyncpg", "sqlalchemy", "SQL"):
        assert marca not in texto, marca


@pytest.mark.seg("SEG-07")
async def test_v2_page_size_desbordado_queda_acotado(
    cliente_api: AsyncClient,
    tenant_valido: Tenant,
) -> None:
    """V2 — ``pageSize`` fuera del rango permitido y ``page`` inválida se
    rechazan con 422; el borde superior sigue funcionando (SEG-07)."""

    headers = tenant_valido.cabeceras()
    for ruta in ("/api/v1/gastos", "/api/v1/auditoria"):
        excedida = await cliente_api.get(
            ruta, params={"pageSize": 1_000_000}, headers=headers
        )
        assert excedida.status_code == 422, excedida.text
        _sin_fuga(excedida.text)

        cero = await cliente_api.get(
            ruta, params={"pageSize": 0}, headers=headers
        )
        assert cero.status_code == 422, cero.text

        pagina = await cliente_api.get(
            ruta, params={"page": 0}, headers=headers
        )
        assert pagina.status_code == 422, pagina.text

        borde = await cliente_api.get(
            ruta, params={"pageSize": 100}, headers=headers
        )
        assert borde.status_code == 200, borde.text
        assert borde.json()["pageSize"] == 100


@pytest.mark.seg("SEG-07")
async def test_v2_valor_negativo_y_fecha_fuera_de_vigencia(
    cliente_api: AsyncClient,
    tenant_valido: Tenant,
) -> None:
    """V2 — un valor negativo o no numérico no crea el gasto y una fecha fuera
    de vigencia se bloquea al confirmar, sin filtrar detalles internos
    (SEG-07)."""

    headers = tenant_valido.cabeceras()
    donante = await crear_donante(cliente_api, headers)
    convenio = await crear_convenio(
        cliente_api, headers, donante_id=donante["id"]
    )
    rubro = convenio["rubros"][0]["id"]
    base = {
        "convenioId": convenio["id"],
        "rubroId": rubro,
        "fechaSoporte": "2026-06-15",
        "proveedorNombre": "Proveedor de prueba",
        "proveedorNit": nit_valido("830114539"),
    }

    for valor in ("-1", "1; DROP TABLE gastos"):
        respuesta = await cliente_api.post(
            "/api/v1/gastos",
            headers={**headers, "Idempotency-Key": f"seg-v5-{uuid4()}"},
            data={**base, "valor": valor},
            files={
                "soporte": (
                    "factura.pdf",
                    b"%PDF-1.4 soporte de prueba FinancIA",
                    "application/pdf",
                )
            },
        )
        assert respuesta.status_code == 422, respuesta.text
        _sin_fuga(respuesta.text)

    gasto = await crear_gasto(
        cliente_api,
        headers,
        convenio_id=convenio["id"],
        rubro_id=rubro,
        fecha_soporte="2025-12-31",
        idempotency_key=f"seg-v5-fecha-{uuid4()}",
    )
    fuera = await cliente_api.post(
        f"/api/v1/gastos/{gasto['id']}/confirmacion",
        headers={**headers, "Idempotency-Key": f"seg-v5-conf-{uuid4()}"},
        json={"rubroId": rubro},
    )
    assert fuera.status_code == 422, fuera.text
    assert fuera.json()["codigo"] == "FUERA_DE_VIGENCIA"
    _sin_fuga(fuera.text)
