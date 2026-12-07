"""Llamada real a las cinco herramientas MCP contra el servidor en ejecución.

Uso (con el stack levantado y el seed aplicado):
    .venv\\Scripts\\python.exe scripts/mcp/demo_herramientas.py

Variables: ``MCP_URL`` (por defecto http://127.0.0.1:8001/mcp),
``FINANCIA_SERVICE_TOKEN``, ``ORGANIZACION_ID``, ``USUARIO_ID``,
``CONVENIO_ID`` y ``RUBRO_ID``. No imprime el token ni el contenido del PDF.
"""

from __future__ import annotations

import asyncio
import base64
import json
import os
from datetime import date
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


def _cabeceras() -> dict[str, str]:
    token = os.environ.get("FINANCIA_SERVICE_TOKEN", "")
    return {
        "Authorization": f"Bearer {token}",
        "X-Organizacion-Id": ORGANIZACION,
        "X-User-Id": USUARIO,
        "X-Rol": "tesorero",
        "X-Actor-Tipo": "Agente",
        "X-Scopes": (
            "fondos:read,gastos:propose,gastos:read,informes:generate,"
            "informes:read,normativa:read,auditoria:read"
        ),
    }


def _resumen(nombre: str, resultado) -> dict[str, Any]:  # type: ignore[no-untyped-def]
    texto = resultado.content[0].text if resultado.content else ""
    try:
        cuerpo = json.loads(texto)
    except json.JSONDecodeError:
        cuerpo = {"texto": texto}
    if nombre == "generar_informe" and isinstance(cuerpo, dict):
        pdf = cuerpo.pop("pdfBase64", "")
        cuerpo["pdfBase64Len"] = len(pdf)
        cuerpo["pdfMagic"] = (
            base64.b64decode(pdf)[:4].decode("latin-1") if pdf else None
        )
    return {
        "herramienta": nombre,
        "isError": resultado.isError,
        "resultado": cuerpo,
    }


async def ejecutar() -> int:
    soporte_pdf = (RAIZ / "tests/fixtures/soportes/factura-materiales.pdf").read_bytes()
    argumentos: list[tuple[str, dict[str, Any]]] = [
        (
            "consultar_saldo_rubro",
            {"convenioId": CONVENIO, "rubroId": RUBRO},
        ),
        (
            "listar_gastos",
            {"convenioId": CONVENIO, "page": 1, "pageSize": 5},
        ),
        (
            "registrar_gasto",
            {
                "convenioId": CONVENIO,
                "rubroId": RUBRO,
                "valor": "500000.00",
                "fechaSoporte": "2026-06-15",
                "proveedor": {
                    "nombre": "Proveedor Demo MCP",
                    "nit": "9001234566",
                },
                "soporte": {
                    "nombreArchivo": "factura-mcp.pdf",
                    "contentType": "application/pdf",
                    "contenidoBase64": base64.b64encode(soporte_pdf).decode(
                        "ascii"
                    ),
                },
                "confirmar": False,
                "idempotencyKey": f"demo-mcp-{os.getpid()}",
            },
        ),
        (
            "generar_informe",
            {
                "convenioId": CONVENIO,
                "fechaCorte": date.today().isoformat(),
                "idempotencyKey": f"demo-informe-{os.getpid()}",
            },
        ),
        (
            "buscar_normativa",
            {"pregunta": "¿Qué gastos admite el régimen tributario especial?"},
        ),
    ]
    async with streamablehttp_client(URL, headers=_cabeceras()) as (
        lectura,
        escritura,
        _,
    ):
        async with ClientSession(lectura, escritura) as sesion:
            await sesion.initialize()
            herramientas = await sesion.list_tools()
            print(
                json.dumps(
                    {
                        "herramientas": [
                            herramienta.name
                            for herramienta in herramientas.tools
                        ]
                    },
                    ensure_ascii=False,
                )
            )
            for nombre, datos in argumentos:
                resultado = await sesion.call_tool(nombre, datos)
                print(
                    json.dumps(
                        _resumen(nombre, resultado),
                        ensure_ascii=False,
                        indent=2,
                    )
                )
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(ejecutar()))
