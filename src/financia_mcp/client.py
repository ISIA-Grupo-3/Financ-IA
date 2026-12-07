"""Cliente HTTP del servidor MCP hacia el API de FinancIA.

No implementa casos de uso ni reformula errores: devuelve la respuesta del API,
incluidos los Problem Details, para que el agente vea el mismo código de
dominio y los mismos permisos. No abre conexiones a PostgreSQL.
"""

from __future__ import annotations

from typing import Any

import httpx

from financia_mcp.comun import ErrorMCP, Identidad, problema_desde_respuesta
from financia_mcp.config import MCPSettings


class FinanciaApiClient:
    """Transporte común de las cinco herramientas MCP."""

    def __init__(
        self,
        settings: MCPSettings,
        *,
        transporte: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._settings = settings
        self._transporte = transporte

    async def solicitar(
        self,
        metodo: str,
        ruta: str,
        *,
        cabeceras: dict[str, str],
        **kwargs: Any,
    ) -> httpx.Response:
        async with httpx.AsyncClient(
            base_url=self._settings.api_base_url.rstrip("/"),
            headers=cabeceras,
            timeout=self._settings.mcp_timeout_seconds,
            transport=self._transporte,
        ) as cliente:
            return await cliente.request(metodo, ruta, **kwargs)

    @staticmethod
    def exigir_exito(respuesta: httpx.Response) -> dict[str, Any]:
        """Devuelve el JSON o lanza un error MCP con el Problem de la API."""

        if respuesta.status_code >= 400:
            problema = problema_desde_respuesta(respuesta)
            raise ErrorMCP(
                status=int(problema["status"]),
                codigo=str(problema["codigo"]),
                title=str(problema["title"]),
                detail=str(problema["detail"]),
                instance=str(problema["instance"]),
                request_id=str(problema["request_id"]),
                trace_id=str(problema["trace_id"]),
            )
        if not respuesta.content:
            return {}
        cuerpo = respuesta.json()
        return cuerpo if isinstance(cuerpo, dict) else {"resultado": cuerpo}

    @staticmethod
    def error(respuesta: httpx.Response) -> ErrorMCP:
        problema = problema_desde_respuesta(respuesta)
        return ErrorMCP(
            status=int(problema["status"]),
            codigo=str(problema["codigo"]),
            title=str(problema["title"]),
            detail=str(problema["detail"]),
            instance=str(problema["instance"]),
            request_id=str(problema["request_id"]),
            trace_id=str(problema["trace_id"]),
        )


def cliente_para(
    settings: MCPSettings, transporte: httpx.AsyncBaseTransport | None
) -> FinanciaApiClient:
    return FinanciaApiClient(settings, transporte=transporte)


__all__ = ["FinanciaApiClient", "Identidad", "cliente_para"]
