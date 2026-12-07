"""Herramienta MCP `generar_informe` (RF-11, RF-12)."""

from __future__ import annotations

import base64
from datetime import date
from typing import Annotated
from uuid import UUID

from mcp.server.fastmcp import Context, FastMCP
from mcp.types import CallToolResult
from pydantic import Field

from financia_mcp.auth import cabeceras_api
from financia_mcp.client import FinanciaApiClient
from financia_mcp.comun import (
    ErrorMCP,
    error_a_resultado,
    resolver_identidad,
    resultado_ok,
)
from financia_mcp.tools._runtime import RuntimeMCP

DESCRIPCION = (
    "Genera el Informe de ejecución de un Convenio a una Fecha de corte y "
    "devuelve el PDF inmutable en base64 junto con líneas y saldos. No "
    "confirma ni anula Gastos.\n"
    "Permisos: informes:generate."
)


def registrar(mcp: FastMCP, runtime: RuntimeMCP) -> None:
    @mcp.tool(name="generar_informe", description=DESCRIPCION)
    async def generar_informe(
        convenioId: UUID,
        fechaCorte: date,
        ctx: Context,
        idempotencyKey: Annotated[
            str | None, Field(min_length=1, max_length=100)
        ] = None,
    ) -> CallToolResult:
        try:
            identidad = resolver_identidad(ctx, runtime.settings)
            cabeceras = cabeceras_api(identidad, runtime.settings)
            if idempotencyKey is not None:
                cabeceras["Idempotency-Key"] = idempotencyKey
            respuesta = await runtime.cliente().solicitar(
                "POST",
                "/api/v1/informes",
                cabeceras=cabeceras,
                json={
                    "convenioId": str(convenioId),
                    "fechaCorte": fechaCorte.isoformat(),
                },
            )
            if respuesta.status_code >= 400:
                return error_a_resultado(FinanciaApiClient.error(respuesta))
            datos = respuesta.json()
            informe_id = datos["id"]
            pdf = await runtime.cliente().solicitar(
                "GET",
                f"/api/v1/informes/{informe_id}/pdf",
                cabeceras=cabeceras_api(identidad, runtime.settings),
            )
            if pdf.status_code >= 400:
                return error_a_resultado(FinanciaApiClient.error(pdf))
            auditoria = await runtime.auditoria_id(
                identidad,
                entidad="InformeEjecucion",
                entidad_id=informe_id,
                accion="generar_informe",
            )
            return resultado_ok(
                {
                    "informeId": informe_id,
                    "convenioId": datos["convenioId"],
                    "fechaCorte": datos["fechaCorte"],
                    "total": datos["total"],
                    "lineas": datos.get("lineas", []),
                    "saldos": datos.get("saldos", []),
                    "hashPdf": datos["hashPdf"],
                    "pdfBase64": base64.b64encode(pdf.content).decode(
                        "ascii"
                    ),
                    "registroAuditoriaId": auditoria,
                }
            )
        except ErrorMCP as exc:
            return error_a_resultado(exc)
