"""Cliente HTTP del servidor MCP hacia el API de FinancIA."""

from __future__ import annotations

from typing import Any

import httpx

from financia_mcp.auth import cabeceras_api
from financia_mcp.config import MCPSettings


class FinanciaApiClient:
    """Transporte común para las futuras herramientas MCP.

    No implementa casos de uso ni reformula errores: devuelve la respuesta del
    API, incluidos los Problem Details, para que el agente vea el mismo código
    de dominio y los mismos permisos.
    """

    def __init__(self, settings: MCPSettings, timeout: float = 10.0) -> None:
        self._settings = settings
        self._timeout = timeout

    async def solicitar(
        self,
        metodo: str,
        ruta: str,
        **kwargs: Any,
    ) -> httpx.Response:
        async with httpx.AsyncClient(
            base_url=self._settings.api_base_url.rstrip("/"),
            headers=cabeceras_api(self._settings),
            timeout=self._timeout,
        ) as cliente:
            return await cliente.request(metodo, ruta, **kwargs)
