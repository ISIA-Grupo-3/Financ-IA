"""Verifica el transporte stdio del servidor MCP con un cliente local."""

from __future__ import annotations

import asyncio
import json
import os
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

RAIZ = Path(__file__).resolve().parents[2]
CONVENIO = "55555555-5555-5555-5555-555555555555"
RUBRO = "77777777-7777-7777-7777-777777777777"


async def ejecutar() -> int:
    entorno = {
        **os.environ,
        "PYTHONPATH": str(RAIZ / "src"),
        "API_BASE_URL": os.environ.get(
            "API_BASE_URL", "http://127.0.0.1:8000"
        ),
        "FINANCIA_SERVICE_TOKEN": os.environ.get(
            "FINANCIA_SERVICE_TOKEN", ""
        ),
        "MCP_ORGANIZACION_ID": os.environ.get(
            "ORGANIZACION_ID", "11111111-1111-1111-1111-111111111111"
        ),
        "MCP_USUARIO_ID": os.environ.get(
            "USUARIO_ID", "22222222-2222-2222-2222-222222222222"
        ),
    }
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "financia_mcp.server", "--transport", "stdio"],
        env=entorno,
    )
    async with stdio_client(params) as (lectura, escritura):
        async with ClientSession(lectura, escritura) as sesion:
            await sesion.initialize()
            herramientas = await sesion.list_tools()
            print(
                json.dumps(
                    {
                        "transporte": "stdio",
                        "herramientas": [
                            herramienta.name
                            for herramienta in herramientas.tools
                        ],
                    },
                    ensure_ascii=False,
                )
            )
            saldo = await sesion.call_tool(
                "consultar_saldo_rubro",
                {"convenioId": CONVENIO, "rubroId": RUBRO},
            )
            print(saldo.content[0].text)
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(ejecutar()))
