"""Contexto compartido de registro de las herramientas MCP."""

from __future__ import annotations

from dataclasses import dataclass

import httpx

from financia_mcp.auth import cabeceras_api
from financia_mcp.client import FinanciaApiClient
from financia_mcp.comun import Identidad
from financia_mcp.config import MCPSettings


@dataclass(frozen=True, slots=True)
class RuntimeMCP:
    settings: MCPSettings
    transporte: httpx.AsyncBaseTransport | None = None

    def cliente(self) -> FinanciaApiClient:
        return FinanciaApiClient(
            self.settings, transporte=self.transporte
        )

    async def auditoria_id(
        self,
        identidad: Identidad,
        *,
        entidad: str,
        entidad_id: str,
        accion: str,
    ) -> str | None:
        """Recupera el ``registroAuditoriaId`` que el middleware anexa."""

        respuesta = await self.cliente().solicitar(
            "GET",
            "/api/v1/auditoria",
            cabeceras=cabeceras_api(identidad, self.settings),
            params={
                "entidad": entidad,
                "entidadId": entidad_id,
                "accion": accion,
                "pageSize": 1,
            },
        )
        if respuesta.status_code >= 400:
            return None
        cuerpo = respuesta.json()
        items = cuerpo.get("items") if isinstance(cuerpo, dict) else None
        if not items:
            return None
        return items[0].get("id")
