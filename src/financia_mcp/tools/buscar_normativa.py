"""Herramienta MCP `buscar_normativa` (RF-08, RF-09, RF-10, RF-12)."""

from __future__ import annotations

from typing import Annotated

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
    "Responde una Consulta normativa con RAG y Citas verificables, o "
    "SinFundamento si ningún Fragmento supera el umbral de relevancia de "
    "0,75. No modifica saldos.\n"
    "Permisos: normativa:read."
)


def registrar(mcp: FastMCP, runtime: RuntimeMCP) -> None:
    @mcp.tool(name="buscar_normativa", description=DESCRIPCION)
    async def buscar_normativa(
        pregunta: Annotated[str, Field(min_length=1, max_length=1000)],
        ctx: Context,
    ) -> CallToolResult:
        try:
            identidad = resolver_identidad(ctx, runtime.settings)
            respuesta = await runtime.cliente().solicitar(
                "POST",
                "/api/v1/consultas-normativas",
                cabeceras=cabeceras_api(identidad, runtime.settings),
                json={"pregunta": pregunta},
            )
            if respuesta.status_code >= 400:
                return error_a_resultado(FinanciaApiClient.error(respuesta))
            datos = respuesta.json()
            consulta_id = datos["id"]
            auditoria = await runtime.auditoria_id(
                identidad,
                entidad="ConsultaNormativa",
                entidad_id=consulta_id,
                accion="consultar_normativa",
            )
            return resultado_ok(
                {
                    "consultaId": consulta_id,
                    "estadoRespuesta": datos["estadoRespuesta"],
                    "respuesta": datos.get("respuesta"),
                    "umbralRelevancia": datos["umbralRelevancia"],
                    "mejorPuntaje": datos.get("mejorPuntaje"),
                    "citas": datos.get("citas", []),
                    "modelo": datos["modelo"],
                    "registroAuditoriaId": auditoria,
                }
            )
        except ErrorMCP as exc:
            return error_a_resultado(exc)
