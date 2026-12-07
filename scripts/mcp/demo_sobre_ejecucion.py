"""Demuestra por MCP que la Confirmación humana hereda SOBRE_EJECUCION.

El cliente se presenta como humano con ``X-Actor-Tipo: Humano`` y
``gastos:write``; el servidor MCP reenvía la identidad y el API aplica
INV-CON-02. El Gasto queda Propuesto y el Saldo no cambia.
"""

from __future__ import annotations

import asyncio
import base64
import json
import os
from pathlib import Path
from typing import Any

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

RAIZ = Path(__file__).resolve().parents[2]
ORGANIZACION = os.environ.get(
    "ORGANIZACION_ID", "11111111-1111-1111-1111-111111111111"
)
USUARIO = os.environ.get(
    "USUARIO_ID", "22222222-2222-2222-2222-222222222222"
)
CONVENIO = os.environ.get(
    "CONVENIO_ID", "55555555-5555-5555-5555-555555555555"
)
RUBRO = os.environ.get(
    "RUBRO_ID", "77777777-7777-7777-7777-777777777777"
)
URL = os.environ.get("MCP_URL", "http://127.0.0.1:8001/mcp")
SCOPES = (
    "fondos:read,gastos:propose,gastos:write,gastos:read,"
    "informes:generate,informes:read,normativa:read,auditoria:read"
)


def _cabeceras() -> dict[str, str]:
    return {
        "X-Organizacion-Id": ORGANIZACION,
        "X-User-Id": USUARIO,
        "X-Rol": "tesorero",
        "X-Actor-Tipo": "Humano",
        "X-Scopes": SCOPES,
    }


def _cuerpo(resultado) -> dict[str, Any]:  # type: ignore[no-untyped-def]
    return json.loads(resultado.content[0].text)


async def ejecutar() -> int:
    soporte = (RAIZ / "tests/fixtures/soportes/factura-materiales.pdf").read_bytes()
    async with streamablehttp_client(URL, headers=_cabeceras()) as (
        lectura,
        escritura,
        _,
    ):
        async with ClientSession(lectura, escritura) as sesion:
            await sesion.initialize()
            intento = await sesion.call_tool(
                "registrar_gasto",
                {
                    "convenioId": CONVENIO,
                    "rubroId": RUBRO,
                    "valor": "99999999.99",
                    "fechaSoporte": "2026-06-15",
                    "proveedor": {
                        "nombre": "Proveedor Demo MCP",
                        "nit": "9001234566",
                    },
                    "soporte": {
                        "nombreArchivo": "factura-mcp-sobre.pdf",
                        "contentType": "application/pdf",
                        "contenidoBase64": base64.b64encode(soporte).decode(
                            "ascii"
                        ),
                    },
                    "confirmar": True,
                    "idempotencyKey": f"demo-sobre-{os.getpid()}",
                },
            )
            print(
                json.dumps(
                    {
                        "herramienta": "registrar_gasto",
                        "confirmar": True,
                        "isError": intento.isError,
                        "problema": _cuerpo(intento),
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            )
            saldo = await sesion.call_tool(
                "consultar_saldo_rubro",
                {"convenioId": CONVENIO, "rubroId": RUBRO},
            )
            print(
                json.dumps(
                    {
                        "herramienta": "consultar_saldo_rubro",
                        "saldoDisponible": _cuerpo(saldo)["saldoDisponible"],
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(ejecutar()))
