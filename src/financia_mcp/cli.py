"""CLI mínima para operar el servidor MCP con un cliente MCP real.

Uso:
    python -m financia_mcp.cli list-tools
    python -m financia_mcp.cli call consultar_saldo_rubro \
        --args '{"convenioId":"...","rubroId":"..."}'

El cliente habla streamable-http con el servidor y envía las cabeceras de
identidad; nunca abre una conexión a PostgreSQL.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
from collections.abc import Sequence
from typing import Any

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client


def _cabeceras(args: argparse.Namespace) -> dict[str, str]:
    cabeceras: dict[str, str] = {}
    if args.token:
        cabeceras["Authorization"] = f"Bearer {args.token}"
    if args.org:
        cabeceras["X-Organizacion-Id"] = args.org
    if args.user:
        cabeceras["X-User-Id"] = args.user
    if args.rol:
        cabeceras["X-Rol"] = args.rol
    if args.actor_tipo:
        cabeceras["X-Actor-Tipo"] = args.actor_tipo
    if args.scopes:
        cabeceras["X-Scopes"] = args.scopes
    return cabeceras


async def _listar(args: argparse.Namespace) -> dict[str, Any]:
    async with streamablehttp_client(
        args.url, headers=_cabeceras(args)
    ) as (lectura, escritura, _):
        async with ClientSession(lectura, escritura) as sesion:
            await sesion.initialize()
            herramientas = await sesion.list_tools()
            return {
                "tools": [
                    {
                        "name": herramienta.name,
                        "description": herramienta.description,
                        "inputSchema": herramienta.inputSchema,
                    }
                    for herramienta in herramientas.tools
                ]
            }


async def _llamar(args: argparse.Namespace) -> dict[str, Any]:
    argumentos = json.loads(args.args or "{}")
    async with streamablehttp_client(
        args.url, headers=_cabeceras(args)
    ) as (lectura, escritura, _):
        async with ClientSession(lectura, escritura) as sesion:
            await sesion.initialize()
            resultado = await sesion.call_tool(args.tool, argumentos)
            return resultado.model_dump(mode="json")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Cliente MCP de FinancIA")
    parser.add_argument(
        "--url",
        default=os.environ.get(
            "MCP_URL", "http://127.0.0.1:8001/mcp"
        ),
    )
    parser.add_argument("--token", default=os.environ.get("MCP_TOKEN"))
    parser.add_argument(
        "--org", default=os.environ.get("MCP_ORGANIZACION_ID")
    )
    parser.add_argument(
        "--user", default=os.environ.get("MCP_USUARIO_ID")
    )
    parser.add_argument("--rol", default=os.environ.get("MCP_ROL"))
    parser.add_argument(
        "--actor-tipo",
        dest="actor_tipo",
        default=os.environ.get("MCP_ACTOR_TIPO"),
    )
    parser.add_argument("--scopes", default=os.environ.get("MCP_SCOPES"))
    subcomandos = parser.add_subparsers(dest="comando", required=True)
    subcomandos.add_parser("list-tools")
    llamar = subcomandos.add_parser("call")
    llamar.add_argument("tool")
    llamar.add_argument("--args", default="{}")
    args = parser.parse_args(argv)

    if args.comando == "list-tools":
        salida = asyncio.run(_listar(args))
    else:
        salida = asyncio.run(_llamar(args))
    print(json.dumps(salida, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
