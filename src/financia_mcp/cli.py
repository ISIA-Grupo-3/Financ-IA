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
from pathlib import Path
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
    if args.args_file is not None:
        texto = Path(args.args_file).read_text(encoding="utf-8")
    else:
        texto = args.args or "{}"
    argumentos = json.loads(texto)
    async with streamablehttp_client(
        args.url, headers=_cabeceras(args)
    ) as (lectura, escritura, _):
        async with ClientSession(lectura, escritura) as sesion:
            await sesion.initialize()
            resultado = await sesion.call_tool(args.tool, argumentos)
            return resultado.model_dump(mode="json")


def _agregar_opciones(
    parser: argparse.ArgumentParser, *, en_subcomando: bool = False
) -> None:
    """Declara las opciones globales también en cada subcomando.

    ``argparse`` solo acepta las opciones del parser principal antes del
    subcomando. El README y el quickstart las escriben después
    (``... call consultar_saldo_rubro --token ...``), por lo que cada
    subcomando las repite con ``SUPPRESS`` para no pisar las del parser
    principal cuando no se indican.
    """

    def por_defecto(valor: str | None) -> str | None:
        return argparse.SUPPRESS if en_subcomando else valor

    parser.add_argument(
        "--url",
        default=por_defecto(
            os.environ.get("MCP_URL", "http://127.0.0.1:8001/mcp")
        ),
    )
    parser.add_argument(
        "--token", default=por_defecto(os.environ.get("MCP_TOKEN"))
    )
    parser.add_argument(
        "--org", default=por_defecto(os.environ.get("MCP_ORGANIZACION_ID"))
    )
    parser.add_argument(
        "--user", default=por_defecto(os.environ.get("MCP_USUARIO_ID"))
    )
    parser.add_argument(
        "--rol", default=por_defecto(os.environ.get("MCP_ROL"))
    )
    parser.add_argument(
        "--actor-tipo",
        dest="actor_tipo",
        default=por_defecto(os.environ.get("MCP_ACTOR_TIPO")),
    )
    parser.add_argument(
        "--scopes", default=por_defecto(os.environ.get("MCP_SCOPES"))
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Cliente MCP de FinancIA")
    _agregar_opciones(parser)
    subcomandos = parser.add_subparsers(dest="comando", required=True)
    listar = subcomandos.add_parser("list-tools")
    _agregar_opciones(listar, en_subcomando=True)
    llamar = subcomandos.add_parser("call")
    _agregar_opciones(llamar, en_subcomando=True)
    llamar.add_argument("tool")
    llamar.add_argument("--args", default="{}")
    llamar.add_argument(
        "--args-file",
        type=Path,
        default=None,
        help=(
            "Archivo UTF-8 con el JSON de argumentos; evita el escapado de "
            "PowerShell para objetos JSON."
        ),
    )
    args = parser.parse_args(argv)

    if args.comando == "list-tools":
        salida = asyncio.run(_listar(args))
    else:
        salida = asyncio.run(_llamar(args))
    print(json.dumps(salida, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
