"""Configuración tipada del proceso FinancIA.

Las variables se leen del entorno y, en desarrollo local, de un archivo `.env`
que nunca se versiona. Los secretos no tienen valores por defecto.
"""

from __future__ import annotations

from decimal import Decimal
from functools import lru_cache

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_NIVELES_LOG = {"CRITICAL", "ERROR", "WARNING", "INFO", "DEBUG"}
_MODOS_LLM = {"gemini", "simulated"}
_MODOS_EMBEDDING = {"gemini", "simulated"}
_UMBRAL_RAG = Decimal("0.75")


class Settings(BaseSettings):
    """Parámetros de ejecución del API y del servidor MCP."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    database_url: str = Field(..., min_length=1)
    gemini_api_key: SecretStr | None = None
    gemini_model: str = Field(default="gemini-3.5-flash-lite", min_length=1)
    embedding_model: str = Field(
        default="gemini-embedding-001", min_length=1
    )
    embedding_dimensions: int = Field(default=768, gt=0)
    embedding_mode: str = "gemini"
    llm_mode: str = "gemini"
    llm_timeout_seconds: float = Field(default=12.0, gt=0)
    llm_cache_dir: str = Field(default=".cache/llm", min_length=1)
    llm_evidence_path: str = Field(
        default="evidence/e2/llm-calls.jsonl", min_length=1
    )
    financia_service_token: SecretStr
    log_level: str = "INFO"
    rag_umbral: Decimal = Field(default=_UMBRAL_RAG, ge=Decimal("0"), le=Decimal("1"))

    @field_validator("llm_mode")
    @classmethod
    def _validar_llm_mode(cls, valor: str) -> str:
        normalizado = valor.strip().lower()
        if not normalizado:
            return "gemini"
        if normalizado not in _MODOS_LLM:
            raise ValueError(
                f"LLM_MODE debe ser uno de {sorted(_MODOS_LLM)}"
            )
        return normalizado

    @field_validator("embedding_mode")
    @classmethod
    def _validar_embedding_mode(cls, valor: str) -> str:
        normalizado = valor.strip().lower()
        if not normalizado:
            return "gemini"
        if normalizado not in _MODOS_EMBEDDING:
            raise ValueError(
                "EMBEDDING_MODE debe ser uno de "
                f"{sorted(_MODOS_EMBEDDING)}"
            )
        return normalizado

    @field_validator("embedding_dimensions")
    @classmethod
    def _validar_dimensiones(cls, valor: int) -> int:
        if valor != 768:
            raise ValueError(
                "EMBEDDING_DIMENSIONS debe ser 768 para coincidir con "
                "normativa.fragmentos.embedding"
            )
        return valor

    @field_validator("database_url")
    @classmethod
    def _validar_database_url(cls, valor: str) -> str:
        if not valor.startswith("postgresql+asyncpg://"):
            raise ValueError(
                "DATABASE_URL debe usar el driver asíncrono postgresql+asyncpg://"
            )
        return valor

    @field_validator("log_level")
    @classmethod
    def _validar_log_level(cls, valor: str) -> str:
        normalizado = valor.upper()
        if normalizado not in _NIVELES_LOG:
            raise ValueError(
                f"LOG_LEVEL debe ser uno de {sorted(_NIVELES_LOG)}"
            )
        return normalizado

    @field_validator("rag_umbral")
    @classmethod
    def _validar_rag_umbral(cls, valor: Decimal) -> Decimal:
        # INV-NOR-01: un Fragmento fundamenta solo si su puntaje supera 0,75.
        if valor != _UMBRAL_RAG:
            raise ValueError("RAG_UMBRAL debe ser exactamente 0.75 (INV-NOR-01)")
        return valor

    @model_validator(mode="after")
    def _sin_clave_usar_simulado(self) -> Settings:
        """Sin ``GEMINI_API_KEY`` no se llama a la red ni se consume cuota.

        El modo simulado es explícito y registrable; nunca sustituye datos
        reales en producción. Con clave presente se respeta ``LLM_MODE`` y
        ``EMBEDDING_MODE``.
        """

        clave = (
            self.gemini_api_key.get_secret_value().strip()
            if self.gemini_api_key is not None
            else ""
        )
        if not clave:
            self.llm_mode = "simulated"
            self.embedding_mode = "simulated"
        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Devuelve la configuración validada una sola vez por proceso."""

    return Settings()
