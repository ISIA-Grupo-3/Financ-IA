"""Utilidades compartidas de las herramientas MCP.

El servidor MCP no conoce el dominio ni la base de datos: solo traduce entre el
contrato de herramientas y la API. Los errores viajan como Problem Details
RFC 9457 sin reformular el ``codigo`` ni el ``status`` que devuelve la API
(contrato §5).
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from mcp.server.fastmcp import Context
from mcp.types import CallToolResult, TextContent

_SLUGS = {
    "NO_AUTENTICADO": "no-autenticado",
    "SIN_PERMISO": "sin-permiso",
    "SOLICITUD_INVALIDA": "solicitud-invalida",
    "NO_ENCONTRADO": "no-encontrado",
    "SOBRE_EJECUCION": "sobre-ejecucion",
    "FUERA_DE_VIGENCIA": "fuera-de-vigencia",
    "LIMITE_ADMINISTRATIVO": "limite-administrativo",
    "SOPORTE_INVALIDO": "soporte-invalido",
    "GASTO_CONFIRMADO_INMUTABLE": "gasto-confirmado-inmutable",
    "CONFLICTO_CONCURRENCIA": "conflicto-concurrencia",
    "LLM_NO_DISPONIBLE": "llm-no-disponible",
    "ERROR_INTERNO": "error-interno",
}


class ErrorMCP(Exception):
    """Error propio del servidor MCP que se devuelve como Problem Details."""

    def __init__(
        self,
        *,
        status: int,
        codigo: str,
        title: str,
        detail: str,
        instance: str = "/mcp",
        request_id: str = "-",
        trace_id: str = "-",
    ) -> None:
        self.status = status
        self.codigo = codigo
        self.title = title
        self.detail = detail
        self.instance = instance
        self.request_id = request_id
        self.trace_id = trace_id
        super().__init__(detail)

    def problema(self) -> dict[str, Any]:
        return {
            "type": (
                "https://financia.example/problems/"
                f"{_SLUGS.get(self.codigo, 'error-interno')}"
            ),
            "title": self.title,
            "status": self.status,
            "detail": self.detail,
            "instance": self.instance,
            "codigo": self.codigo,
            "request_id": self.request_id,
            "trace_id": self.trace_id,
        }


@dataclass(frozen=True, slots=True)
class Identidad:
    """Identidad de la llamada MCP, resuelta desde cabeceras o entorno."""

    organizacion_id: str
    usuario_id: str
    rol: str
    actor_tipo: str
    scopes: frozenset[str]
    request_id: str
    trace_id: str
    authorization: str | None = None


def cabeceras_entrada(ctx: Context | None) -> dict[str, str]:
    """Cabeceras HTTP de la petición MCP; vacío en stdio o sin contexto."""

    if ctx is None:
        return {}
    try:
        peticion = ctx.request_context.request
    except (ValueError, AttributeError):
        return {}
    if peticion is None:
        return {}
    cabeceras = getattr(peticion, "headers", None)
    if cabeceras is None:
        return {}
    return {clave.lower(): valor for clave, valor in cabeceras.items()}


def _cabecera(
    cabeceras: dict[str, str], nombre: str, por_defecto: str | None
) -> str | None:
    valor = cabeceras.get(nombre.lower())
    if valor is not None and valor.strip():
        return valor.strip()
    return por_defecto


def resolver_identidad(ctx: Context | None, settings) -> Identidad:  # type: ignore[no-untyped-def]
    """Resuelve organización y usuario sin aceptarlos como entrada de la tool.

    En HTTP se leen de las cabeceras de la petición MCP; en stdio se usan las
    variables ``MCP_ORGANIZACION_ID`` y ``MCP_USUARIO_ID``. La organización
    nunca forma parte del esquema de entrada de las herramientas.
    """

    cabeceras = cabeceras_entrada(ctx)
    organizacion = _cabecera(
        cabeceras,
        "x-organizacion-id",
        str(settings.mcp_organizacion_id)
        if settings.mcp_organizacion_id is not None
        else None,
    )
    usuario = _cabecera(
        cabeceras,
        "x-user-id",
        str(settings.mcp_usuario_id)
        if settings.mcp_usuario_id is not None
        else None,
    )
    request_id = _cabecera(cabeceras, "x-request-id", "-") or "-"
    trace_id = _cabecera(cabeceras, "x-trace-id", "-") or "-"
    if organizacion is None or usuario is None:
        raise ErrorMCP(
            status=401,
            codigo="NO_AUTENTICADO",
            title="No autenticado",
            detail=(
                "La llamada MCP exige X-Organizacion-Id y X-User-Id, o "
                "MCP_ORGANIZACION_ID y MCP_USUARIO_ID en modo stdio."
            ),
            request_id=request_id,
            trace_id=trace_id,
        )

    rol = _cabecera(cabeceras, "x-rol", settings.mcp_rol) or settings.mcp_rol
    actor_tipo = (
        _cabecera(cabeceras, "x-actor-tipo", settings.mcp_actor_tipo)
        or settings.mcp_actor_tipo
    )
    scopes_texto = (
        _cabecera(cabeceras, "x-scopes", settings.mcp_scopes)
        or settings.mcp_scopes
    )
    scopes = frozenset(
        scope.strip() for scope in scopes_texto.split(",") if scope.strip()
    )
    authorization = None
    valor_auth = cabeceras.get("authorization")
    if valor_auth and valor_auth.strip():
        authorization = valor_auth.strip()

    return Identidad(
        organizacion_id=organizacion,
        usuario_id=usuario,
        rol=rol,
        actor_tipo=actor_tipo,
        scopes=scopes,
        request_id=request_id,
        trace_id=trace_id,
        authorization=authorization,
    )


def es_humano(identidad: Identidad) -> bool:
    return identidad.actor_tipo.strip().lower() == "humano"


def puede_confirmar(identidad: Identidad) -> bool:
    """La Confirmación exige un actor humano con ``gastos:write``."""

    return es_humano(identidad) and "gastos:write" in identidad.scopes


def resultado_ok(payload: dict[str, Any]) -> CallToolResult:
    """Resultado exitoso con texto JSON y contenido estructurado idéntico."""

    texto = json.dumps(payload, ensure_ascii=False, default=str)
    return CallToolResult(
        content=[TextContent(type="text", text=texto)],
        structuredContent=payload,
        isError=False,
    )


def resultado_error(problema: dict[str, Any]) -> CallToolResult:
    """Error MCP con el mismo Problem Details de la API, sin prefijos."""

    texto = json.dumps(problema, ensure_ascii=False, default=str)
    return CallToolResult(
        content=[TextContent(type="text", text=texto)],
        structuredContent=problema,
        isError=True,
    )


def error_a_resultado(exc: ErrorMCP) -> CallToolResult:
    return resultado_error(exc.problema())


def problema_desde_respuesta(respuesta) -> dict[str, Any]:  # type: ignore[no-untyped-def]
    """Extrae el Problem Details de una respuesta HTTP de la API."""

    try:
        cuerpo = respuesta.json()
    except ValueError:
        cuerpo = {}
    if not isinstance(cuerpo, dict):
        cuerpo = {}
    return {
        "type": cuerpo.get(
            "type", "https://financia.example/problems/error-interno"
        ),
        "title": cuerpo.get("title", "Error de la API"),
        "status": cuerpo.get("status", respuesta.status_code),
        "detail": cuerpo.get("detail", "La API rechazó la operación."),
        "instance": cuerpo.get("instance", str(respuesta.request.url.path)),
        "codigo": cuerpo.get("codigo", "ERROR_INTERNO"),
        "request_id": cuerpo.get("request_id", "-"),
        "trace_id": cuerpo.get("trace_id", "-"),
    }
