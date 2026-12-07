"""Servidor MCP de FinancIA.

En C3 solo se levanta el esqueleto: no se registran herramientas de negocio.
Las cinco herramientas del contrato (`registrar_gasto`, `consultar_saldo_rubro`,
`listar_gastos`, `generar_informe`, `buscar_normativa`) se implementarán en US7.
"""

from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from financia.shared.observability.logging import configurar_logging
from financia_mcp.config import get_mcp_settings


def crear_servidor() -> FastMCP:
    settings = get_mcp_settings()
    configurar_logging(settings.log_level)
    return FastMCP(
        "financia-mcp",
        instructions=(
            "Servidor MCP de FinancIA. El agente solo propone; la confirmación "
            "es humana y toda operación pasa por el API."
        ),
        host=settings.mcp_host,
        port=settings.mcp_port,
    )


mcp = crear_servidor()


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
