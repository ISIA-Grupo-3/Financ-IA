"""Pruebas de contrato del servidor MCP de C8 (RF-12).

Usan el cliente MCP en memoria del SDK y un transporte HTTP simulado: no
levantan PostgreSQL ni un proveedor LLM. La prueba de fronteras inspecciona
AST/importaciones para demostrar que el proceso MCP no puede abrir la base.
"""

from __future__ import annotations

import ast
import base64
import json
from pathlib import Path
from uuid import UUID

import httpx
import pytest
from mcp.shared.memory import create_connected_server_and_client_session
from pydantic import SecretStr

from financia_mcp.config import SCOPES_AGENTE, MCPSettings
from financia_mcp.server import crear_servidor

ORGANIZACION = UUID("11111111-1111-1111-1111-111111111111")
USUARIO = UUID("22222222-2222-2222-2222-222222222222")
CONVENIO = UUID("33333333-3333-3333-3333-333333333333")
RUBRO = UUID("44444444-4444-4444-4444-444444444444")
GASTO = UUID("55555555-5555-5555-5555-555555555555")
AUDITORIA = UUID("66666666-6666-6666-6666-666666666666")
INFORME = UUID("77777777-7777-7777-7777-777777777777")
CONSULTA = UUID("88888888-8888-8888-8888-888888888888")
RAIZ_MCP = Path(__file__).resolve().parents[2] / "src" / "financia_mcp"


def _settings(**overrides) -> MCPSettings:
    valores = {
        "financia_service_token": SecretStr("test-service-token"),
        "api_base_url": "http://api.test",
        "mcp_organizacion_id": ORGANIZACION,
        "mcp_usuario_id": USUARIO,
        "mcp_actor_tipo": "Agente",
        "mcp_scopes": SCOPES_AGENTE,
    }
    valores.update(overrides)
    return MCPSettings(**valores)  # type: ignore[arg-type]


async def _listar(servidor) -> list:
    async with create_connected_server_and_client_session(servidor) as sesion:
        await sesion.initialize()
        resultado = await sesion.list_tools()
        return resultado.tools


async def _llamar(servidor, herramienta: str, argumentos: dict):
    async with create_connected_server_and_client_session(servidor) as sesion:
        await sesion.initialize()
        return await sesion.call_tool(herramienta, argumentos)


def _texto(resultado) -> dict:
    return json.loads(resultado.content[0].text)


def _problema(codigo: str, status: int) -> dict:
    return {
        "type": f"https://financia.example/problems/{codigo.lower()}",
        "title": codigo,
        "status": status,
        "detail": f"Detalle de {codigo}",
        "instance": "/api/v1/gastos",
        "codigo": codigo,
        "request_id": "req-1",
        "trace_id": "trace-1",
    }


@pytest.mark.rf("RF-12")
async def test_rf12_exactamente_cinco_herramientas_y_esquemas() -> None:
    """Escenario: Exponer las cinco herramientas MCP"""
    servidor = crear_servidor(_settings())
    herramientas = await _listar(servidor)
    nombres = {herramienta.name for herramienta in herramientas}

    assert nombres == {
        "registrar_gasto",
        "consultar_saldo_rubro",
        "listar_gastos",
        "generar_informe",
        "buscar_normativa",
    }
    assert "confirmar_gasto" not in nombres
    assert len(herramientas) == 5

    por_nombre = {herramienta.name: herramienta for herramienta in herramientas}
    for herramienta in herramientas:
        assert "Permisos:" in (herramienta.description or "")

    registrar = por_nombre["registrar_gasto"].inputSchema
    assert set(registrar["properties"]) == {
        "convenioId",
        "rubroId",
        "valor",
        "fechaSoporte",
        "proveedor",
        "esAdministrativo",
        "soporte",
        "confirmar",
        "idempotencyKey",
    }
    assert {
        "convenioId",
        "valor",
        "fechaSoporte",
        "proveedor",
        "soporte",
    } <= set(registrar["required"])
    assert "organizacionId" not in registrar["properties"]
    assert "estado" not in registrar["properties"]

    saldo = por_nombre["consultar_saldo_rubro"].inputSchema
    assert {"convenioId", "rubroId"} <= set(saldo["required"])

    listado = por_nombre["listar_gastos"].inputSchema
    assert {"page", "pageSize", "estado"} <= set(listado["properties"])

    informe = por_nombre["generar_informe"].inputSchema
    assert {"convenioId", "fechaCorte"} <= set(informe["required"])

    normativa = por_nombre["buscar_normativa"].inputSchema
    assert "pregunta" in normativa["required"]
    assert normativa["properties"]["pregunta"]["maxLength"] == 1000


@pytest.mark.nfr("NFR-10")
def test_nfr10_mcp_no_importa_orm_ni_contextos_de_negocio() -> None:
    prohibidos = {
        "asyncpg",
        "sqlalchemy",
        "psycopg",
        "psycopg2",
        "financia.api",
        "financia.shared.infrastructure.db",
        "financia.shared.infrastructure.orm",
    }
    importados: set[str] = set()
    for archivo in RAIZ_MCP.rglob("*.py"):
        arbol = ast.parse(archivo.read_text(encoding="utf-8"))
        for nodo in ast.walk(arbol):
            if isinstance(nodo, ast.Import):
                importados.update(alias.name for alias in nodo.names)
            elif isinstance(nodo, ast.ImportFrom) and nodo.module:
                importados.add(nodo.module)

    for modulo in importados:
        assert modulo not in prohibidos, f"{modulo} importado en financia_mcp"
        assert not modulo.startswith("financia.contexts"), (
            f"El MCP importa un contexto de negocio: {modulo}"
        )


@pytest.mark.rf("RF-12")
async def test_rf12_registrar_gasto_hereda_sobre_ejecucion() -> None:
    """Escenario: Las herramientas MCP heredan los invariantes de la API"""
    llamadas: list[str] = []

    def handler(peticion: httpx.Request) -> httpx.Response:
        llamadas.append(f"{peticion.method} {peticion.url.path}")
        if peticion.url.path == "/api/v1/gastos":
            return httpx.Response(
                201,
                json={
                    "id": str(GASTO),
                    "estado": "Propuesto",
                    "valor": "500000.00",
                    "fechaSoporte": "2026-06-15",
                    "rubroId": str(RUBRO),
                    "propuesta": None,
                },
            )
        if peticion.url.path.endswith("/confirmacion"):
            return httpx.Response(
                409, json=_problema("SOBRE_EJECUCION", 409)
            )
        raise AssertionError(f"Llamada inesperada: {peticion.url}")

    servidor = crear_servidor(
        _settings(
            mcp_actor_tipo="Humano",
            mcp_scopes="gastos:propose,gastos:write,fondos:read",
        ),
        transporte=httpx.MockTransport(handler),
    )
    soporte = base64.b64encode(b"%PDF-1.4 soporte").decode("ascii")
    resultado = await _llamar(
        servidor,
        "registrar_gasto",
        {
            "convenioId": str(CONVENIO),
            "rubroId": str(RUBRO),
            "valor": "500000.00",
            "fechaSoporte": "2026-06-15",
            "proveedor": {
                "nombre": "Proveedor Demo",
                "nit": "9001234566",
            },
            "soporte": {
                "nombreArchivo": "factura.pdf",
                "contentType": "application/pdf",
                "contenidoBase64": soporte,
            },
            "confirmar": True,
        },
    )

    assert resultado.isError is True
    problema = _texto(resultado)
    assert problema["codigo"] == "SOBRE_EJECUCION"
    assert problema["status"] == 409
    assert problema["request_id"] == "req-1"
    assert problema["trace_id"] == "trace-1"
    assert "POST /api/v1/gastos" in llamadas
    assert (
        "POST /api/v1/gastos/"
        "55555555-5555-5555-5555-555555555555/confirmacion"
    ) in llamadas


@pytest.mark.rf("RF-12")
async def test_rf12_agente_no_puede_confirmar_y_no_llama_al_api() -> None:
    llamadas: list[str] = []

    def handler(peticion: httpx.Request) -> httpx.Response:
        llamadas.append(peticion.url.path)
        raise AssertionError("El agente no debe llamar al API para confirmar")

    servidor = crear_servidor(
        _settings(), transporte=httpx.MockTransport(handler)
    )
    soporte = base64.b64encode(b"%PDF-1.4 soporte").decode("ascii")
    resultado = await _llamar(
        servidor,
        "registrar_gasto",
        {
            "convenioId": str(CONVENIO),
            "rubroId": str(RUBRO),
            "valor": "500000.00",
            "fechaSoporte": "2026-06-15",
            "proveedor": {
                "nombre": "Proveedor Demo",
                "nit": "9001234566",
            },
            "soporte": {
                "nombreArchivo": "factura.pdf",
                "contentType": "application/pdf",
                "contenidoBase64": soporte,
            },
            "confirmar": True,
        },
    )

    assert resultado.isError is True
    problema = _texto(resultado)
    assert problema["codigo"] == "SIN_PERMISO"
    assert problema["status"] == 403
    assert llamadas == []


@pytest.mark.rf("RF-12")
async def test_rf12_sin_token_de_servicio_responde_401() -> None:
    def handler(peticion: httpx.Request) -> httpx.Response:
        raise AssertionError("No debe llamarse al API sin token de servicio")

    servidor = crear_servidor(
        _settings(financia_service_token=SecretStr("")),
        transporte=httpx.MockTransport(handler),
    )
    resultado = await _llamar(
        servidor,
        "consultar_saldo_rubro",
        {"convenioId": str(CONVENIO), "rubroId": str(RUBRO)},
    )

    assert resultado.isError is True
    problema = _texto(resultado)
    assert problema["codigo"] == "NO_AUTENTICADO"
    assert problema["status"] == 401


@pytest.mark.rf("RF-12")
async def test_rf12_cuatro_herramientas_de_lectura_mapean_el_contrato() -> None:
    pdf = b"%PDF-1.4 informe"

    def handler(peticion: httpx.Request) -> httpx.Response:
        ruta = peticion.url.path
        if ruta.endswith("/saldo"):
            return httpx.Response(
                200,
                json={
                    "convenioId": str(CONVENIO),
                    "rubroId": str(RUBRO),
                    "codigo": "MAT",
                    "nombre": "Materiales",
                    "tope": "6000000.00",
                    "ejecutado": "500000.00",
                    "saldoDisponible": "5500000.00",
                    "ejecutadoAdministrativo": "0.00",
                    "limiteAdministrativo": "600000.00",
                    "vigenciaInicio": "2026-01-01",
                    "vigenciaFin": "2026-12-31",
                    "version": 3,
                },
            )
        if ruta == "/api/v1/gastos":
            return httpx.Response(
                200,
                json={
                    "items": [{"id": str(GASTO)}],
                    "page": 1,
                    "pageSize": 20,
                    "total": 1,
                },
            )
        if ruta == f"/api/v1/convenios/{CONVENIO}/informes":
            return httpx.Response(
                201,
                json={
                    "id": str(INFORME),
                    "convenioId": str(CONVENIO),
                    "fechaCorte": "2026-11-30",
                    "total": "500000.00",
                    "lineas": [],
                    "saldos": [],
                    "hashPdf": "a" * 64,
                },
            )
        if ruta.endswith("/pdf"):
            return httpx.Response(
                200, content=pdf, headers={"Content-Type": "application/pdf"}
            )
        if ruta == "/api/v1/consultas-normativas":
            return httpx.Response(
                200,
                json={
                    "id": str(CONSULTA),
                    "estadoRespuesta": "SinFundamento",
                    "respuesta": "Sin fundamento en el corpus.",
                    "umbralRelevancia": 0.75,
                    "mejorPuntaje": 0.6,
                    "citas": [],
                    "modelo": "gemini-3.5-flash-lite",
                },
            )
        if ruta == "/api/v1/auditoria":
            return httpx.Response(
                200,
                json={"items": [{"id": str(AUDITORIA)}], "total": 1},
            )
        raise AssertionError(f"Llamada inesperada: {peticion.url}")

    servidor = crear_servidor(_settings(), transporte=httpx.MockTransport(handler))

    saldo = await _llamar(
        servidor,
        "consultar_saldo_rubro",
        {"convenioId": str(CONVENIO), "rubroId": str(RUBRO)},
    )
    assert saldo.isError is False
    assert _texto(saldo)["saldoDisponible"] == "5500000.00"

    gastos = await _llamar(servidor, "listar_gastos", {"page": 1})
    assert gastos.isError is False
    assert _texto(gastos)["total"] == 1

    informe = await _llamar(
        servidor,
        "generar_informe",
        {"convenioId": str(CONVENIO), "fechaCorte": "2026-11-30"},
    )
    assert informe.isError is False
    cuerpo_informe = _texto(informe)
    assert cuerpo_informe["pdfBase64"] == base64.b64encode(pdf).decode("ascii")
    assert cuerpo_informe["registroAuditoriaId"] == str(AUDITORIA)

    normativa = await _llamar(
        servidor,
        "buscar_normativa",
        {"pregunta": "¿Qué gastos admite el RTE?"},
    )
    assert normativa.isError is False
    assert _texto(normativa)["estadoRespuesta"] == "SinFundamento"
