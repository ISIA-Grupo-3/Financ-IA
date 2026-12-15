"""Contrato y flujo HTTP de POST/GET /consultas-normativas (RF-08/09/10)."""

from __future__ import annotations

import pytest

from financia.contexts.asesoria_normativa.infrastructure.embeddings import (
    SimulatedEmbeddingAdapter,
)
from tests.fixtures.preguntas_normativas import (
    PREGUNTAS_DENTRO,
    PREGUNTAS_FUERA,
)
from tests.identidad import sembrar_identidad
from tests.integration.c7_helpers import ingerir_corpus, limpiar_normativa


def _cabeceras(organizacion_id, usuario_id) -> dict[str, str]:
    return {
        "X-Organizacion-Id": str(organizacion_id),
        "X-User-Id": str(usuario_id),
        "X-Scopes": "normativa:read",
    }


async def _preparar(app_api) -> None:
    async with app_api.state.sessionmaker() as session:
        await limpiar_normativa(session)
        await ingerir_corpus(
            session,
            SimulatedEmbeddingAdapter(
                modelo="gemini-embedding-001", dimensiones=768
            ),
        )
        await session.commit()


@pytest.mark.rf("RF-08")
async def test_c7_endpoint_json_por_defecto_con_cita(
    app_api, cliente_api, fabrica_sesiones
) -> None:
    """Escenario: Responder consulta normativa con citas verificables"""
    await _preparar(app_api)
    cabeceras = _cabeceras(*await sembrar_identidad(fabrica_sesiones))

    respuesta = await cliente_api.post(
        "/api/v1/consultas-normativas",
        json={"pregunta": PREGUNTAS_DENTRO[0]},
        headers=cabeceras,
    )

    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["estadoRespuesta"] == "Fundamentada"
    assert cuerpo["umbralRelevancia"] == 0.75
    assert cuerpo["respuesta"]
    assert cuerpo["citas"]
    assert cuerpo["citas"][0]["tituloDocumento"]
    assert cuerpo["citas"][0]["versionDocumento"] >= 1
    assert cuerpo["citas"][0]["fragmentoTexto"]
    assert respuesta.headers["x-recuperacion"] == "lexica"
    assert "x-latencia-recuperacion-ms" in respuesta.headers

    consulta_id = cuerpo["id"]
    detalle = await cliente_api.get(
        f"/api/v1/consultas-normativas/{consulta_id}", headers=cabeceras
    )
    assert detalle.status_code == 200
    assert detalle.json()["id"] == consulta_id


@pytest.mark.rf("RF-09")
async def test_c7_endpoint_sin_fundamento_no_cita(
    app_api, cliente_api, fabrica_sesiones
) -> None:
    """Escenario: Declarar sin fundamento cuando el corpus no cubre la pregunta"""
    await _preparar(app_api)

    respuesta = await cliente_api.post(
        "/api/v1/consultas-normativas",
        json={"pregunta": PREGUNTAS_FUERA[0]},
        headers=_cabeceras(*await sembrar_identidad(fabrica_sesiones)),
    )

    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["estadoRespuesta"] == "SinFundamento"
    assert cuerpo["citas"] == []
    assert cuerpo["respuesta"] == (
        "Sin fundamento en el corpus normativo disponible."
    )


@pytest.mark.rf("RF-08")
async def test_c7_endpoint_streaming_opcional_apagado_por_defecto(
    app_api, cliente_api, fabrica_sesiones
) -> None:
    await _preparar(app_api)
    cabeceras = _cabeceras(*await sembrar_identidad(fabrica_sesiones))

    por_defecto = await cliente_api.post(
        "/api/v1/consultas-normativas",
        json={"pregunta": PREGUNTAS_DENTRO[0]},
        headers=cabeceras,
    )
    assert por_defecto.headers["content-type"].startswith("application/json")

    streaming = await cliente_api.post(
        "/api/v1/consultas-normativas",
        json={"pregunta": PREGUNTAS_DENTRO[0], "stream": True},
        headers=cabeceras,
    )
    assert streaming.status_code == 200
    assert streaming.headers["content-type"].startswith("text/event-stream")
    assert "event: etapa" in streaming.text
    assert '"etapa": "recuperacion"' in streaming.text
    assert '"etapa": "generacion"' in streaming.text
    assert "event: final" in streaming.text
    assert '"estadoRespuesta": "Fundamentada"' in streaming.text
