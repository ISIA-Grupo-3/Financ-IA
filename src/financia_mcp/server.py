"""Servidor MCP de FinancIA.

Expone exactamente las cinco herramientas del contrato
(`registrar_gasto`, `consultar_saldo_rubro`, `listar_gastos`, `generar_informe`
y `buscar_normativa`). No existe una sexta herramienta de confirmación y el
proceso no importa ni abre conexiones a la base de datos: toda operación viaja
por el API con ``FINANCIA_SERVICE_TOKEN`` y las cabeceras de organización y
usuario (constitución III y E2-03).

Transportes:
- ``streamable-http`` en ``MCP_PORT`` (por defecto 8001).
- ``stdio`` para clientes locales.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

import httpx
from mcp.server.fastmcp import FastMCP

from financia.shared.observability.logging import configurar_logging
from financia_mcp.config import MCPSettings, get_mcp_settings
from financia_mcp.tools import (
    buscar_normativa,
    consultar_saldo_rubro,
    generar_informe,
    listar_gastos,
    registrar_gasto,
)
from financia_mcp.tools._runtime import RuntimeMCP

INSTRUCCIONES = (
    "Servidor MCP de FinancIA. El agente solo propone; la confirmación es "
    "humana y toda operación pasa por el API. No hay acceso directo a la base "
    "de datos."
)


def crear_servidor(
    settings: MCPSettings | None = None,
    *,
    transporte: httpx.AsyncBaseTransport | None = None,
) -> FastMCP:
    """Registra las cinco herramientas y devuelve el servidor FastMCP."""

    settings = settings or get_mcp_settings()
    # En stdio, stdout es el canal JSON-RPC: los logs van a stderr.
    configurar_logging(settings.log_level, stream=sys.stderr)
    runtime = RuntimeMCP(settings=settings, transporte=transporte)
    servidor = FastMCP(
        "financia-mcp",
        instructions=INSTRUCCIONES,
        host=settings.mcp_host,
        port=settings.mcp_port,
    )
    registrar_gasto.registrar(servidor, runtime)
    consultar_saldo_rubro.registrar(servidor, runtime)
    listar_gastos.registrar(servidor, runtime)
    generar_informe.registrar(servidor, runtime)
    buscar_normativa.registrar(servidor, runtime)
    return servidor


mcp = crear_servidor()


def main(argv: Sequence[str] | None = None) -> int:
    """Arranca el transporte elegido; por defecto streamable-http."""

    parser = argparse.ArgumentParser(description="Servidor MCP de FinancIA")
    parser.add_argument(
        "--transport",
        choices=["streamable-http", "stdio"],
        default=get_mcp_settings().mcp_transport,
    )
    args = parser.parse_args(argv)
    mcp.run(transport=args.transport)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
