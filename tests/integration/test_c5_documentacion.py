"""Documentación OpenAPI de los endpoints C5."""

from __future__ import annotations

import pytest


@pytest.mark.rf("RF-06")
async def test_docs_expone_los_endpoints_c5(cliente_api) -> None:
    docs = await cliente_api.get("/docs")
    assert docs.status_code == 200
    assert "swagger" in docs.text.lower()

    esquema = await cliente_api.get("/openapi.json")
    assert esquema.status_code == 200
    rutas = esquema.json()["paths"]
    for ruta in (
        "/api/v1/donantes",
        "/api/v1/donantes/{donanteId}",
        "/api/v1/convenios",
        "/api/v1/convenios/{convenioId}",
        "/api/v1/convenios/{convenioId}/rubros/{rubroId}/saldo",
        "/api/v1/gastos",
        "/api/v1/gastos/{gastoId}",
        "/api/v1/gastos/{gastoId}/confirmacion",
        "/api/v1/gastos/{gastoId}/anulacion",
        "/api/v1/auditoria",
        "/api/v1/auditoria/{registroId}",
    ):
        assert ruta in rutas
