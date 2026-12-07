"""Arranque sin ``GEMINI_API_KEY`` en modo simulado (NFR-06).

El README promete que un clon limpio sin clave arranca sin red y sin cuota.
Esta prueba fija ese comportamiento en la configuración tipada.
"""

from __future__ import annotations

import pytest

from financia.shared.infrastructure.config import Settings

_BASE = {
    "database_url": "postgresql+asyncpg://financia:clave@localhost:5432/financia",
    "financia_service_token": "token-de-prueba",
    "llm_mode": "gemini",
    "embedding_mode": "gemini",
}


@pytest.mark.nfr("NFR-06")
def test_nfr06_sin_gemini_api_key_fuerza_modo_simulado() -> None:
    settings = Settings(_env_file=None, gemini_api_key=None, **_BASE)

    assert settings.llm_mode == "simulated"
    assert settings.embedding_mode == "simulated"


@pytest.mark.nfr("NFR-06")
def test_nfr06_gemini_api_key_vacia_fuerza_modo_simulado() -> None:
    settings = Settings(_env_file=None, gemini_api_key="   ", **_BASE)

    assert settings.llm_mode == "simulated"
    assert settings.embedding_mode == "simulated"


@pytest.mark.nfr("NFR-06")
def test_nfr06_con_gemini_api_key_respeta_modos_configurados() -> None:
    settings = Settings(_env_file=None, gemini_api_key="clave", **_BASE)

    assert settings.llm_mode == "gemini"
    assert settings.embedding_mode == "gemini"
