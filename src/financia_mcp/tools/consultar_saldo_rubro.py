"""Herramienta MCP `consultar_saldo_rubro` (RF-05, RF-12)."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from mcp.server.fastmcp import Context, FastMCP
from mcp.types import CallToolResult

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
    "Devuelve el tope, lo ejecutado y el Saldo disponible de un Rubro, más el "
    "límite administrativo y la vigencia del Convenio. No modifica nada.\n"
    "Permisos: fondos:read."
)


def registrar(mcp: FastMCP, runtime: RuntimeMCP) -> None:
    @mcp.tool(name="consultar_saldo_rubro", description=DESCRIPCION)
    async def consultar_saldo_rubro(
        convenioId: UUID,
        rubroId: UUID,
        ctx: Context,
    ) -> CallToolResult:
        try:
            identidad = resolver_identidad(ctx, runtime.settings)
            respuesta = await runtime.cliente().solicitar(
                "GET",
                (
                    f"/api/v1/convenios/{convenioId}/rubros/"
                    f"{rubroId}/saldo"
                ),
                cabeceras=cabeceras_api(identidad, runtime.settings),
            )
            if respuesta.status_code >= 400:
                return error_a_resultado(
                    FinanciaApiClient.error(respuesta)
                )
            datos: dict[str, Any] = respuesta.json()
            return resultado_ok(
                {
                    "convenioId": datos["convenioId"],
                    "rubroId": datos["rubroId"],
                    "codigo": datos["codigo"],
                    "nombre": datos["nombre"],
                    "tope": datos["tope"],
                    "ejecutado": datos["ejecutado"],
                    "saldoDisponible": datos["saldoDisponible"],
                    "ejecutadoAdministrativo": datos[
                        "ejecutadoAdministrativo"
                    ],
                    "limiteAdministrativo": datos[
                        "limiteAdministrativo"
                    ],
                    "vigenciaInicio": datos["vigenciaInicio"],
                    "vigenciaFin": datos["vigenciaFin"],
                    "version": datos["version"],
                }
            )
        except ErrorMCP as exc:
            return error_a_resultado(exc)
