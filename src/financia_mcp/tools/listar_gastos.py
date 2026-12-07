"""Herramienta MCP `listar_gastos` (RF-12)."""

from __future__ import annotations

from datetime import date
from typing import Annotated, Any, Literal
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
    "Lista los Gastos del tenant con filtros por Convenio, Rubro, estado y "
    "rango de fechas de Soporte. No modifica nada.\n"
    "Permisos: gastos:read."
)


def registrar(mcp: FastMCP, runtime: RuntimeMCP) -> None:
    @mcp.tool(name="listar_gastos", description=DESCRIPCION)
    async def listar_gastos(
        ctx: Context,
        convenioId: UUID | None = None,
        rubroId: UUID | None = None,
        estado: Literal["Propuesto", "Confirmado", "Anulado"] | None = None,
        desde: date | None = None,
        hasta: date | None = None,
        page: Annotated[int, Field(ge=1)] = 1,
        pageSize: Annotated[int, Field(ge=1, le=100)] = 20,
    ) -> CallToolResult:
        try:
            identidad = resolver_identidad(ctx, runtime.settings)
            parametros: dict[str, Any] = {
                "page": page,
                "pageSize": pageSize,
            }
            if convenioId is not None:
                parametros["convenioId"] = str(convenioId)
            if rubroId is not None:
                parametros["rubroId"] = str(rubroId)
            if estado is not None:
                parametros["estado"] = estado
            if desde is not None:
                parametros["desde"] = desde.isoformat()
            if hasta is not None:
                parametros["hasta"] = hasta.isoformat()
            respuesta = await runtime.cliente().solicitar(
                "GET",
                "/api/v1/gastos",
                cabeceras=cabeceras_api(identidad, runtime.settings),
                params=parametros,
            )
            if respuesta.status_code >= 400:
                return error_a_resultado(FinanciaApiClient.error(respuesta))
            datos = respuesta.json()
            return resultado_ok(
                {
                    "items": datos.get("items", []),
                    "page": datos.get("page", page),
                    "pageSize": datos.get("pageSize", pageSize),
                    "total": datos.get("total", 0),
                }
            )
        except ErrorMCP as exc:
            return error_a_resultado(exc)
