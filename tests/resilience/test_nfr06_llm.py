"""Resiliencia real y medible del proveedor LLM (NFR-06).

Demuestra la secuencia 1/2/4 s, la apertura tras 5 fallos en 60 s, la
suspensión de llamadas mientras el circuito está abierto y el aviso en menos de
1 s. Usa un reloj y un `sleep` inyectables para que la prueba sea determinista.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import pytest

from financia.contexts.asistencia_ia.application.llm_contracts import (
    ExtraccionRealizada,
    SolicitudExtraccion,
)
from financia.contexts.asistencia_ia.application.llm_errors import (
    ProveedorNoDisponibleError,
)
from financia.contexts.asistencia_ia.infrastructure.circuit_breaker import (
    CircuitBreaker,
)
from financia.contexts.asistencia_ia.infrastructure.extraction_cache import (
    ExtractionCache,
)
from financia.contexts.asistencia_ia.infrastructure.llm_log import LLMCallLogger
from financia.contexts.asistencia_ia.infrastructure.resilient_provider import (
    ResilientProvider,
)
from financia.shared.domain.errors import LlmNoDisponibleError


class _RelojFalso:
    def __init__(self) -> None:
        self.ahora = 0.0

    def monotonic(self) -> float:
        return self.ahora

    def avanzar(self, segundos: float) -> None:
        self.ahora += segundos


class _Proveedor503:
    proveedor = "simulado-503"
    modelo = "gemini-3.5-flash-lite"
    version_prompt = "extraccion@1.0.0"
    prompt_hash = "a" * 64

    def __init__(self) -> None:
        self.llamadas = 0

    async def extraer(
        self, solicitud: SolicitudExtraccion
    ) -> ExtraccionRealizada:
        self.llamadas += 1
        raise ProveedorNoDisponibleError("503 Service Unavailable")


def _provider(tmp_path: Path, reloj: _RelojFalso, dormir):
    return ResilientProvider(
        proveedor=_Proveedor503(),
        cache=ExtractionCache(tmp_path / "cache"),
        logger=LLMCallLogger(tmp_path / "llm-calls.jsonl", truncar=True),
        breaker=CircuitBreaker(reloj=reloj.monotonic),
        timeout_segundos=1.0,
        dormir=dormir,
    )


@pytest.mark.nfr("NFR-06")
async def test_nfr06_reintentos_1_2_4_y_apertura_del_circuito(
    tmp_path,
) -> None:
    """Escenario: Reintentos y circuit breaker ante fallos del proveedor LLM"""
    reloj = _RelojFalso()
    esperas: list[float] = []

    async def dormir(segundos: float) -> None:
        esperas.append(segundos)
        reloj.avanzar(segundos)

    proveedor = _provider(tmp_path, reloj, dormir)
    solicitud = SolicitudExtraccion(
        contenido=b"factura con proveedor 503",
        content_type="application/pdf",
        nombre_archivo="factura-503.pdf",
    )

    # Primer gasto: 4 intentos (inicial + 3 reintentos) y esperas 1, 2 y 4.
    with pytest.raises(LlmNoDisponibleError):
        await proveedor.extraer(solicitud)
    assert esperas == [1.0, 2.0, 4.0]
    assert proveedor._proveedor.llamadas == 4

    # Segundo gasto: el quinto fallo abre el circuito y no se espera más.
    with pytest.raises(LlmNoDisponibleError):
        await proveedor.extraer(solicitud)
    assert esperas == [1.0, 2.0, 4.0]
    assert proveedor._proveedor.llamadas == 5
    assert (await proveedor._breaker.estado()).abierto is True

    # Tercer gasto: aviso inmediato, sin tocar al proveedor.
    inicio = time.perf_counter()
    with pytest.raises(LlmNoDisponibleError):
        await proveedor.extraer(solicitud)
    aviso_ms = (time.perf_counter() - inicio) * 1000
    assert aviso_ms < 1000
    assert proveedor._proveedor.llamadas == 5

    eventos = [
        json.loads(linea)
        for linea in (tmp_path / "llm-calls.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ]
    resultados = [evento["resultado"] for evento in eventos]
    assert resultados.count("error") == 5
    assert resultados.count("circuito_abierto") == 1
    assert any(
        evento["resultado"] == "circuito_abierto"
        and evento["latencia_ms"] == 0.0
        for evento in eventos
    )
