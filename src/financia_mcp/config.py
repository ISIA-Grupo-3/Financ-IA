"""Configuración del servidor MCP."""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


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
    mcp_port: int = Field(default=9000, ge=1, le=65535)
    log_level: str = "INFO"


@lru_cache(maxsize=1)
def get_mcp_settings() -> MCPSettings:
    return MCPSettings()
