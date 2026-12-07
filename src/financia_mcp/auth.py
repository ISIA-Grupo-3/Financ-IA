"""Credenciales y cabeceras del servidor MCP para llamar al API.

El agente usa ``FINANCIA_SERVICE_TOKEN`` y hereda los scopes de Agente del API.
La Confirmación es humana: solo una identidad ``Humano`` con ``gastos:write``
puede pedir ``confirmar=true`` y el servidor MCP reenvía sus cabeceras de
identidad; el agente recibe 403 sin llamar a la API (constitución III).
"""

from __future__ import annotations

from financia_mcp.comun import ErrorMCP, Identidad, puede_confirmar
from financia_mcp.config import MCPSettings


def _cabeceras_comunes(identidad: Identidad) -> dict[str, str]:
    cabeceras = {
        "Accept": "application/json",
        "X-Organizacion-Id": identidad.organizacion_id,
        "X-User-Id": identidad.usuario_id,
        "X-Rol": identidad.rol,
    }
    if identidad.request_id != "-":
        cabeceras["X-Request-ID"] = identidad.request_id
    if identidad.trace_id != "-":
        cabeceras["X-Trace-ID"] = identidad.trace_id
    return cabeceras


def cabeceras_api(
    identidad: Identidad,
    settings: MCPSettings,
    *,
    confirmar: bool = False,
) -> dict[str, str]:
    """Devuelve las cabeceras del API sin registrar el token en logs."""

    cabeceras = _cabeceras_comunes(identidad)
    if confirmar:
        if not puede_confirmar(identidad):
            raise ErrorMCP(
                status=403,
                codigo="SIN_PERMISO",
                title="Sin permiso",
                detail=(
                    "La Confirmación exige un actor humano con scope "
                    "gastos:write; el agente solo propone (constitución III)."
                ),
                request_id=identidad.request_id,
                trace_id=identidad.trace_id,
            )
        cabeceras["X-Actor-Tipo"] = "Humano"
        cabeceras["X-Scopes"] = ",".join(sorted(identidad.scopes))
        if identidad.authorization:
            cabeceras["Authorization"] = identidad.authorization
        return cabeceras

    token = settings.financia_service_token.get_secret_value().strip()
    if not token:
        raise ErrorMCP(
            status=401,
            codigo="NO_AUTENTICADO",
            title="No autenticado",
            detail=(
                "Falta FINANCIA_SERVICE_TOKEN; el servidor MCP no puede "
                "autenticarse contra el API."
            ),
            request_id=identidad.request_id,
            trace_id=identidad.trace_id,
        )
    cabeceras["Authorization"] = f"Bearer {token}"
    cabeceras["X-Actor-Tipo"] = "Agente"
    cabeceras["X-Scopes"] = settings.mcp_scopes
    return cabeceras
