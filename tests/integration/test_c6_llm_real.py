"""Prueba de integración real con Gemini (desactivada por defecto).

Solo corre con `RUN_LLM_TESTS=1` y una `GEMINI_API_KEY` válida. Consume cuota
real; por eso no forma parte de la suite por defecto.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from financia.contexts.asistencia_ia.application.llm_contracts import (
    SolicitudExtraccion,
)
from financia.contexts.asistencia_ia.infrastructure.gemini_provider import (
    GeminiAdapter,
)
from financia.shared.infrastructure.config import get_settings

_FIXTURE = (
    Path(__file__).resolve().parents[1]
    / "fixtures"
    / "soportes"
    / "factura-materiales.pdf"
)

_API_KEY = os.getenv("GEMINI_API_KEY") or (
    get_settings().gemini_api_key.get_secret_value()
    if get_settings().gemini_api_key is not None
    else ""
)

pytestmark = [
    pytest.mark.llm_real,
    pytest.mark.rf("RF-04"),
    pytest.mark.skipif(
        os.getenv("RUN_LLM_TESTS") != "1" or not _API_KEY,
        reason=(
            "Prueba real desactivada: requiere RUN_LLM_TESTS=1 y "
            "GEMINI_API_KEY con cuota."
        ),
    ),
]


async def test_rf04_gemini_real_extrae_cinco_campos_con_confianza() -> None:
    settings = get_settings()
    adaptador = GeminiAdapter(
        api_key=_API_KEY,
        modelo=settings.gemini_model,
        timeout_segundos=60.0,
    )

    resultado = await adaptador.extraer(
        SolicitudExtraccion(
            contenido=_FIXTURE.read_bytes(),
            content_type="application/pdf",
            nombre_archivo=_FIXTURE.name,
        )
    )

    assert resultado.modelo == settings.gemini_model
    assert resultado.version_prompt == "extraccion@1.0.0"
    assert len(resultado.prompt_hash) == 64
    assert resultado.datos.proveedor.valor
    assert len(resultado.datos.nit.valor) == 10
    assert resultado.datos.fecha.valor.isoformat()
    assert resultado.datos.valor.valor >= 0
    assert resultado.datos.items.valor
    for confianza in (
        resultado.datos.proveedor.confianza,
        resultado.datos.nit.confianza,
        resultado.datos.fecha.confianza,
        resultado.datos.valor.confianza,
        resultado.datos.items.confianza,
    ):
        assert 0 <= confianza <= 1
