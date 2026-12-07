"""Pruebas unitarias del adaptador simulado y del contrato LLM (RF-04)."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from financia.contexts.asistencia_ia.application.llm_contracts import (
    SolicitudExtraccion,
)
from financia.contexts.asistencia_ia.application.llm_errors import (
    RespuestaInvalidaError,
)
from financia.contexts.asistencia_ia.infrastructure.extraction_cache import (
    ExtractionCache,
)
from financia.contexts.asistencia_ia.infrastructure.gemini_provider import (
    GeminiAdapter,
)
from financia.contexts.asistencia_ia.infrastructure.llm_log import LLMCallLogger
from financia.contexts.asistencia_ia.infrastructure.resilient_provider import (
    ResilientProvider,
)
from financia.contexts.asistencia_ia.infrastructure.simulated_provider import (
    SimulatedAdapter,
)

_FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "soportes"


def _solicitud(nombre: str, content_type: str) -> SolicitudExtraccion:
    return SolicitudExtraccion(
        contenido=(_FIXTURES / nombre).read_bytes(),
        content_type=content_type,
        nombre_archivo=nombre,
    )


@pytest.mark.rf("RF-04")
async def test_rf04_simulado_es_determinista_y_extrae_cinco_campos() -> None:
    """Escenario: Extraer campos del soporte con confianza por campo"""
    adaptador = SimulatedAdapter()
    solicitud = _solicitud("factura-materiales.pdf", "application/pdf")

    primera = await adaptador.extraer(solicitud)
    segunda = await adaptador.extraer(solicitud)

    assert primera.datos == segunda.datos
    assert primera.modelo == "simulado-determinista"
    assert primera.version_prompt == "extraccion@1.0.0"
    assert len(primera.prompt_hash) == 64
    assert primera.datos.proveedor.valor == "Ferretería Central S.A.S."
    assert primera.datos.nit.valor == "9001234566"
    assert primera.datos.fecha.valor.isoformat() == "2026-06-15"
    assert str(primera.datos.valor.valor) == "500000.00"
    assert primera.datos.items.valor[0].descripcion
    assert 0 <= primera.datos.fecha.confianza <= 1


@pytest.mark.rf("RF-04")
async def test_rf04_tres_fixtures_tienen_salidas_distintas_y_validas() -> None:
    adaptador = SimulatedAdapter()
    fixtures = [
        _solicitud("factura-materiales.pdf", "application/pdf"),
        _solicitud("factura-transporte.jpg", "image/jpeg"),
        _solicitud("factura-servicios.png", "image/png"),
    ]
    resultados = [await adaptador.extraer(solicitud) for solicitud in fixtures]

    assert len({resultado.datos.nit.valor for resultado in resultados}) == 3
    assert len({str(resultado.datos.valor.valor) for resultado in resultados}) == 3
    for resultado in resultados:
        assert resultado.datos.proveedor.confianza >= 0
        assert resultado.datos.nit.confianza >= 0
        assert resultado.datos.items.confianza >= 0


@pytest.mark.rf("RF-04")
async def test_rf04_fecha_ilegible_se_marca_para_revision_humana() -> None:
    """Escenario: Señalar campos de baja confianza para revisión humana"""
    adaptador = SimulatedAdapter()
    solicitud = SolicitudExtraccion(
        contenido=b"contenido de prueba con fecha ilegible",
        content_type="application/pdf",
        nombre_archivo="factura-fecha-ilegible.pdf",
    )
    resultado = await adaptador.extraer(solicitud)
    assert resultado.datos.fecha.confianza < 0.80


@pytest.mark.rf("RF-04")
async def test_rf04_cache_por_sha256_evita_segunda_llamada(tmp_path) -> None:
    logger = LLMCallLogger(tmp_path / "llm-calls.jsonl", truncar=True)
    proveedor = ResilientProvider(
        proveedor=SimulatedAdapter(),
        cache=ExtractionCache(tmp_path / "cache"),
        logger=logger,
    )
    solicitud = _solicitud("factura-materiales.pdf", "application/pdf")

    primera = await proveedor.extraer(solicitud)
    segunda = await proveedor.extraer(solicitud)

    assert primera.desde_cache is False
    assert segunda.desde_cache is True
    assert segunda.datos == primera.datos
    lineas = [
        json.loads(linea)
        for linea in (tmp_path / "llm-calls.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ]
    assert [linea["resultado"] for linea in lineas] == ["ok", "cache_hit"]
    assert lineas[1]["latencia_ms"] == 0.0


class _ClienteGeminiFalso:
    def __init__(self, respuestas: list[str]) -> None:
        self.llamadas: list[dict] = []
        self._respuestas = list(respuestas)
        self.aio = SimpleNamespace(
            models=SimpleNamespace(generate_content=self._generar)
        )

    async def _generar(self, *, model, contents, config):
        self.llamadas.append(
            {"model": model, "contents": contents, "config": config}
        )
        texto = self._respuestas.pop(0)
        return SimpleNamespace(
            text=texto,
            usage_metadata=SimpleNamespace(
                prompt_token_count=11, candidates_token_count=22
            ),
        )


_VALIDA = (
    '{"proveedor":{"valor":"Proveedor X","confianza":0.9},'
    '"nit":{"valor":"9001234566","confianza":0.95},'
    '"fecha":{"valor":"2026-06-15","confianza":0.9},'
    '"valor":{"valor":"500000.00","confianza":0.99},'
    '"items":{"valor":[{"descripcion":"Cemento","cantidad":1,'
    '"valor":500000}],"confianza":0.9}}'
)


@pytest.mark.rf("RF-04")
async def test_rf04_json_invalido_reintenta_una_vez_con_correccion(
    tmp_path,
) -> None:
    cliente = _ClienteGeminiFalso(["{no es json", _VALIDA])
    logger = LLMCallLogger(tmp_path / "gemini.jsonl", truncar=True)
    adaptador = GeminiAdapter(
        api_key=None,
        modelo="gemini-3.5-flash-lite",
        cliente=cliente,
        logger=logger,
    )

    resultado = await adaptador.extraer(
        _solicitud("factura-materiales.pdf", "application/pdf")
    )

    assert resultado.datos.nit.valor == "9001234566"
    assert resultado.tokens_entrada == 11
    assert resultado.tokens_salida == 22
    assert len(cliente.llamadas) == 2
    assert "CORRECCIÓN OBLIGATORIA" in cliente.llamadas[1]["contents"][0]
    eventos = [
        json.loads(linea)
        for linea in (tmp_path / "gemini.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ]
    assert any(evento["resultado"] == "json_invalido" for evento in eventos)
    assert any(
        evento["resultado"] == "ok_correccion" for evento in eventos
    )


@pytest.mark.rf("RF-04")
async def test_rf04_json_invalido_dos_veces_falla_sin_tercer_intento() -> None:
    cliente = _ClienteGeminiFalso(["{no es json", "{tampoco"])
    adaptador = GeminiAdapter(
        api_key=None,
        modelo="gemini-3.5-flash-lite",
        cliente=cliente,
    )

    with pytest.raises(RespuestaInvalidaError):
        await adaptador.extraer(
            _solicitud("factura-materiales.pdf", "application/pdf")
        )
    assert len(cliente.llamadas) == 2
