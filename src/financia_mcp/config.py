"""Configuración del servidor MCP."""

from __future__ import annotations

from functools import lru_cache
from uuid import UUID

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

SCOPES_AGENTE = (
    "fondos:read,gastos:propose,gastos:read,informes:generate,"
    "informes:read,normativa:read,auditoria:read"
)


class MCPSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    api_base_url: str = Field(default="http://api:8000", min_length=1)
    financia_service_token: SecretStr
    mcp_host: str = "0.0.0.0"
    mcp_port: int = Field(default=8001, ge=1, le=65535)
    mcp_transport: str = "streamable-http"
    mcp_organizacion_id: UUID | None = None
    mcp_usuario_id: UUID | None = None
    mcp_rol: str = "tesorero"
    mcp_actor_tipo: str = "Agente"
    mcp_scopes: str = SCOPES_AGENTE
    mcp_timeout_seconds: float = Field(default=15.0, gt=0)
    log_level: str = "INFO"


@lru_cache(maxsize=1)
def get_mcp_settings() -> MCPSettings:
    return MCPSettings()
