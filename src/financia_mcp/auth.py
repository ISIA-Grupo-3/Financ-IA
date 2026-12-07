"""Credenciales del servidor MCP para llamar al API.

El servidor MCP no tiene acceso directo a la base de datos: toda operación de
negocio viaja por el API y hereda sus permisos e invariantes (E2-03).
"""

from __future__ import annotations

from financia_mcp.config import MCPSettings


def cabeceras_api(settings: MCPSettings) -> dict[str, str]:
    """Devuelve las cabeceras de servicio sin exponer el token en logs."""

    token = settings.financia_service_token.get_secret_value()
    return {
        "Authorization": f"Bearer {token}",
        "Accept": "application/json",
    }
