"""Pruebas de contrato de casos borde del servidor MCP (RF-12, RF-03, RF-06).

Amplían `test_c8_mcp_tools.py` con las ramas no cubiertas de
`registrar_gasto` (soporte inválido, confirmación por agente, aviso 503 de la
propuesta, idempotencia), `listar_gastos` (filtros), `comun.py` (identidad sin
cabeceras, Problem Details degradados) y la CLI del cliente MCP.
"""

from __future__ import annotations

import base64
import json
from types import SimpleNamespace
from uuid import UUID

import httpx
import pytest
from mcp.shared.memory import create_connected_server_and_client_session
from pydantic import SecretStr

from financia_mcp import cli
from financia_mcp.comun import (
    ErrorMCP,
    cabeceras_entrada,
    problema_desde_respuesta,
    resolver_identidad,
)
from financia_mcp.config import SCOPES_AGENTE, MCPSettings
from financia_mcp.server import crear_servidor

ORGANIZACION = UUID("11111111-1111-1111-1111-111111111111")
USUARIO = UUID("22222222-2222-2222-2222-222222222222")
CONVENIO = UUID("33333333-3333-3333-3333-333333333333")
RUBRO = UUID("44444444-4444-4444-4444-444444444444")
GASTO = UUID("55555555-5555-5555-5555-555555555555")

_SOPORTE = base64.b64encode(b"%PDF-1.4 soporte valido").decode("ascii")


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


def _argumentos_registrar(**overrides) -> dict:
    argumentos = {
        "convenioId": str(CONVENIO),
        "valor": "500000.00",
        "fechaSoporte": "2026-06-15",
        "proveedor": {"nombre": "Papelería El Lápiz", "nit": "900.123.456-6"},
        "soporte": {
            "nombreArchivo": "factura.pdf",
            "contentType": "application/pdf",
            "contenidoBase64": _SOPORTE,
        },
    }
    argumentos.update(overrides)
    return argumentos


# ---------------------------------------------------------------------------
# registrar_gasto: soporte inválido (RF-03) y confirmación (RF-06, RF-12)
# ---------------------------------------------------------------------------


@pytest.mark.rf("RF-03")
async def test_registrar_gasto_con_base64_invalido_devuelve_soporte_invalido() -> None:
    servidor = crear_servidor(_settings())
    resultado = await _llamar(
        servidor,
        "registrar_gasto",
        _argumentos_registrar(
            soporte={
                "nombreArchivo": "factura.pdf",
                "contentType": "application/pdf",
                "contenidoBase64": "no-es-base64!!",
            }
        ),
    )
    problema = _texto(resultado)
    assert resultado.isError
    assert problema["codigo"] == "SOPORTE_INVALIDO"
    assert problema["status"] == 422


@pytest.mark.rf("RF-03")
async def test_registrar_gasto_con_soporte_sobre_10mb_se_rechaza() -> None:
    """El límite de 10 MB es inclusivo: 10.485.761 bytes se rechazan."""

    servidor = crear_servidor(_settings())
    contenido = b"\x00" * (10_485_761)
    resultado = await _llamar(
        servidor,
        "registrar_gasto",
        _argumentos_registrar(
            soporte={
                "nombreArchivo": "factura.pdf",
                "contentType": "application/pdf",
                "contenidoBase64": base64.b64encode(contenido).decode(
                    "ascii"
                ),
            }
        ),
    )
    assert resultado.isError
    assert _texto(resultado)["codigo"] == "SOPORTE_INVALIDO"


@pytest.mark.rf("RF-06")
async def test_registrar_gasto_con_confirmar_true_por_agente_da_403() -> None:
    """Constitución III: el agente nunca confirma; la API ni se entera."""

    llamadas: list[str] = []

    def handler(peticion: httpx.Request) -> httpx.Response:
        llamadas.append(f"{peticion.method} {peticion.url.path}")
        raise AssertionError("La API no debe llamarse si el agente confirma")

    servidor = crear_servidor(
        _settings(), transporte=httpx.MockTransport(handler)
    )
    resultado = await _llamar(
        servidor,
        "registrar_gasto",
        _argumentos_registrar(confirmar=True),
    )
    problema = _texto(resultado)
    assert resultado.isError
    assert problema["codigo"] == "SIN_PERMISO"
    assert problema["status"] == 403
    assert llamadas == []


@pytest.mark.rf("RF-12")
async def test_registrar_gasto_propaga_el_problem_details_de_la_api() -> None:
    def handler(peticion: httpx.Request) -> httpx.Response:
        return httpx.Response(409, json=_problema("SOBRE_EJECUCION", 409))

    servidor = crear_servidor(
        _settings(), transporte=httpx.MockTransport(handler)
    )
    resultado = await _llamar(
        servidor, "registrar_gasto", _argumentos_registrar()
    )
    problema = _texto(resultado)
    assert resultado.isError
    assert problema["codigo"] == "SOBRE_EJECUCION"
    assert problema["status"] == 409
    assert problema["request_id"] == "req-1"


@pytest.mark.nfr("NFR-06")
async def test_registrar_gasto_con_propuesta_503_devuelve_gasto_y_aviso() -> None:
    """Si la extracción no está disponible, el Gasto queda creado y se avisa."""

    def handler(peticion: httpx.Request) -> httpx.Response:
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
        if peticion.url.path.endswith("/propuesta"):
            return httpx.Response(503, json=_problema("LLM_NO_DISPONIBLE", 503))
        if peticion.url.path == "/api/v1/auditoria":
            return httpx.Response(
                200, json={"items": [{"id": "aud-1"}], "total": 1}
            )
        raise AssertionError(f"Llamada inesperada: {peticion.url}")

    servidor = crear_servidor(
        _settings(), transporte=httpx.MockTransport(handler)
    )
    resultado = await _llamar(
        servidor, "registrar_gasto", _argumentos_registrar()
    )
    datos = _texto(resultado)
    assert not resultado.isError
    assert datos["gastoId"] == str(GASTO)
    assert datos["estado"] == "Propuesto"
    assert datos["propuesta"] is None
    assert datos["aviso"] == "Detalle de LLM_NO_DISPONIBLE"


@pytest.mark.rf("RF-06")
async def test_registrar_gasto_confirmado_por_humano_con_gastos_write() -> None:
    rutas: list[str] = []
    cabeceras_vistas: dict[str, str] = {}

    def handler(peticion: httpx.Request) -> httpx.Response:
        rutas.append(f"{peticion.method} {peticion.url.path}")
        if peticion.url.path == "/api/v1/gastos":
            return httpx.Response(
                201,
                json={
                    "id": str(GASTO),
                    "estado": "Propuesto",
                    "valor": "500000.00",
                    "fechaSoporte": "2026-06-15",
                    "rubroId": str(RUBRO),
                    "propuesta": {
                        "id": "p1",
                        "gastoId": str(GASTO),
                        "modelo": "simulado",
                        "versionPrompt": "v1",
                        "campos": [],
                    },
                },
            )
        if peticion.url.path.endswith("/confirmacion"):
            cabeceras_vistas.update(peticion.headers)
            return httpx.Response(
                201,
                json={
                    "gastoId": str(GASTO),
                    "estado": "Confirmado",
                    "valor": "500000.00",
                    "fechaSoporte": "2026-06-15",
                    "saldoRubro": {"monto": "9500000.00", "moneda": "COP"},
                    "registroAuditoriaId": "aud-1",
                },
            )
        raise AssertionError(f"Llamada inesperada: {peticion.url}")

    servidor = crear_servidor(
        _settings(
            mcp_actor_tipo="Humano",
            mcp_scopes="gastos:propose,gastos:write",
        ),
        transporte=httpx.MockTransport(handler),
    )
    resultado = await _llamar(
        servidor,
        "registrar_gasto",
        _argumentos_registrar(confirmar=True, idempotencyKey="idem-1"),
    )
    datos = _texto(resultado)
    assert not resultado.isError
    assert datos["estado"] == "Confirmado"
    assert datos["saldoRubro"]["monto"] == "9500000.00"
    assert datos["propuesta"]["modelo"] == "simulado"
    assert datos["aviso"] is None
    # La confirmación usa la identidad humana y la clave de idempotencia.
    assert cabeceras_vistas.get("x-actor-tipo") == "Humano"
    assert cabeceras_vistas.get("idempotency-key") == "idem-1"
    assert rutas[-1].endswith("/confirmacion")


# ---------------------------------------------------------------------------
# listar_gastos: filtros (RF-12)
# ---------------------------------------------------------------------------


@pytest.mark.rf("RF-12")
async def test_listar_gastos_envia_todos_los_filtros_a_la_api() -> None:
    querystrings: list[str] = []

    def handler(peticion: httpx.Request) -> httpx.Response:
        querystrings.append(str(peticion.url.params))
        return httpx.Response(
            200,
            json={"items": [], "page": 2, "pageSize": 50, "total": 0},
        )

    servidor = crear_servidor(
        _settings(), transporte=httpx.MockTransport(handler)
    )
    resultado = await _llamar(
        servidor,
        "listar_gastos",
        {
            "convenioId": str(CONVENIO),
            "rubroId": str(RUBRO),
            "estado": "Confirmado",
            "desde": "2026-01-01",
            "hasta": "2026-06-30",
            "page": 2,
            "pageSize": 50,
        },
    )
    datos = _texto(resultado)
    assert not resultado.isError
    assert datos == {"items": [], "page": 2, "pageSize": 50, "total": 0}
    params = querystrings[0]
    assert f"convenioId={CONVENIO}" in params
    assert f"rubroId={RUBRO}" in params
    assert "estado=Confirmado" in params
    assert "desde=2026-01-01" in params
    assert "hasta=2026-06-30" in params


@pytest.mark.rf("RF-12")
async def test_listar_gastos_propaga_el_error_de_la_api() -> None:
    def handler(peticion: httpx.Request) -> httpx.Response:
        return httpx.Response(400, json=_problema("SOLICITUD_INVALIDA", 400))

    servidor = crear_servidor(
        _settings(), transporte=httpx.MockTransport(handler)
    )
    resultado = await _llamar(servidor, "listar_gastos", {"page": 1})
    problema = _texto(resultado)
    assert resultado.isError
    assert problema["codigo"] == "SOLICITUD_INVALIDA"
    assert problema["status"] == 400


# ---------------------------------------------------------------------------
# comun.py: identidad y Problem Details degradados (RF-13, NFR-10)
# ---------------------------------------------------------------------------


@pytest.mark.rf("RF-13")
def test_resolver_identidad_sin_organizacion_ni_usuario_da_401() -> None:
    settings = _settings(mcp_organizacion_id=None, mcp_usuario_id=None)
    with pytest.raises(ErrorMCP) as excinfo:
        resolver_identidad(None, settings)
    assert excinfo.value.status == 401
    assert excinfo.value.codigo == "NO_AUTENTICADO"


@pytest.mark.rf("RF-13")
def test_cabeceras_entrada_sin_contexto_devuelve_vacio() -> None:
    assert cabeceras_entrada(None) == {}


@pytest.mark.nfr("NFR-10")
def test_problema_desde_respuesta_con_cuerpo_no_json_usa_defaults() -> None:
    respuesta = httpx.Response(
        500,
        content=b"Internal Server Error",
        request=httpx.Request("GET", "http://api.test/api/v1/gastos"),
    )
    problema = problema_desde_respuesta(respuesta)
    assert problema["codigo"] == "ERROR_INTERNO"
    assert problema["status"] == 500
    assert problema["instance"] == "/api/v1/gastos"


@pytest.mark.nfr("NFR-10")
def test_problema_desde_respuesta_con_cuerpo_no_dict_usa_defaults() -> None:
    respuesta = httpx.Response(
        502,
        json=["no", "es", "dict"],
        request=httpx.Request("GET", "http://api.test/api/v1/gastos"),
    )
    problema = problema_desde_respuesta(respuesta)
    assert problema["codigo"] == "ERROR_INTERNO"
    assert problema["status"] == 502


# ---------------------------------------------------------------------------
# CLI del cliente MCP (RF-12)
# ---------------------------------------------------------------------------


class _SesionFalsa:
    """Doble del `ClientSession` del SDK: registra lo que se le pide."""

    def __init__(self) -> None:
        self.inicializada = False
        self.herramienta: str | None = None
        self.argumentos: dict | None = None

    async def __aenter__(self) -> _SesionFalsa:
        return self

    async def __aexit__(self, *exc) -> None:  # noqa: ANN002
        return None

    async def initialize(self) -> None:
        self.inicializada = True

    async def list_tools(self):
        return SimpleNamespace(
            tools=[
                SimpleNamespace(
                    name="consultar_saldo_rubro",
                    description="Consulta el saldo",
                    inputSchema={"type": "object"},
                )
            ]
        )

    async def call_tool(self, herramienta: str, argumentos: dict):
        self.herramienta = herramienta
        self.argumentos = argumentos
        return SimpleNamespace(
            model_dump=lambda mode="json": {"llamada": herramienta}
        )


@pytest.mark.rf("RF-12")
def test_cli_cabeceras_construye_todas_las_cabeceras_de_identidad() -> None:
    args = SimpleNamespace(
        token="tok",
        org="org-1",
        user="usr-1",
        rol="tesorero",
        actor_tipo="Humano",
        scopes="gastos:read",
    )
    cabeceras = cli._cabeceras(args)
    assert cabeceras == {
        "Authorization": "Bearer tok",
        "X-Organizacion-Id": "org-1",
        "X-User-Id": "usr-1",
        "X-Rol": "tesorero",
        "X-Actor-Tipo": "Humano",
        "X-Scopes": "gastos:read",
    }


@pytest.mark.rf("RF-12")
def test_cli_list_tools_usa_la_url_y_cabeceras(monkeypatch, capsys) -> None:
    sesion = _SesionFalsa()
    urls: list[str] = []

    class _TransporteFalso:
        def __init__(self, url, headers):  # noqa: ANN001
            urls.append(url)

        async def __aenter__(self):
            return (None, None, None)

        async def __aexit__(self, *exc):
            return None

    monkeypatch.setattr(cli, "streamablehttp_client", _TransporteFalso)
    monkeypatch.setattr(cli, "ClientSession", lambda r, w: sesion)

    codigo = cli.main(
        [
            "list-tools",
            "--url",
            "http://127.0.0.1:8001/mcp",
            "--token",
            "tok",
            "--org",
            "org-1",
        ]
    )
    salida = json.loads(capsys.readouterr().out)
    assert codigo == 0
    assert sesion.inicializada
    assert urls == ["http://127.0.0.1:8001/mcp"]
    assert salida["tools"][0]["name"] == "consultar_saldo_rubro"


@pytest.mark.rf("RF-12")
def test_cli_call_con_args_file_carga_el_json(monkeypatch, capsys, tmp_path) -> None:
    sesion = _SesionFalsa()
    archivo = tmp_path / "args.json"
    archivo.write_text('{"convenioId": "c-1"}', encoding="utf-8")

    class _TransporteFalso:
        def __init__(self, url, headers):  # noqa: ANN001
            pass

        async def __aenter__(self):
            return (None, None, None)

        async def __aexit__(self, *exc):
            return None

    monkeypatch.setattr(cli, "streamablehttp_client", _TransporteFalso)
    monkeypatch.setattr(cli, "ClientSession", lambda r, w: sesion)

    codigo = cli.main(
        ["call", "consultar_saldo_rubro", "--args-file", str(archivo)]
    )
    salida = capsys.readouterr().out
    assert codigo == 0
    assert sesion.herramienta == "consultar_saldo_rubro"
    assert sesion.argumentos == {"convenioId": "c-1"}
    assert json.loads(salida) == {"llamada": "consultar_saldo_rubro"}
