"""Integración C7: 10 preguntas con cita y 4 fuera de corpus SinFundamento."""

from __future__ import annotations

from decimal import Decimal

import pytest

from financia.contexts.asesoria_normativa.application.responder_consulta import (
    MENSAJE_SIN_FUNDAMENTO,
    ResponderConsulta,
)
from financia.contexts.asesoria_normativa.domain.estado_respuesta import (
    EstadoRespuesta,
)
from financia.contexts.asesoria_normativa.infrastructure.embeddings import (
    SimulatedEmbeddingAdapter,
)
from financia.contexts.asesoria_normativa.infrastructure.generacion import (
    SimulatedLLMAdapter,
)
from financia.contexts.asesoria_normativa.infrastructure.rag_repository import (
    RagSqlAlchemyRepository,
)
from financia.contexts.asesoria_normativa.infrastructure.repositories import (
    ConsultaNormativaSqlAlchemyRepository,
)
from financia.shared.domain.ids import nuevo_id
from tests.fixtures.preguntas_normativas import (
    PREGUNTAS_DENTRO,
    PREGUNTAS_FUERA,
)
from tests.integration.c7_helpers import ingerir_corpus, limpiar_normativa


class _EmbeddingFijo:
    """Consulta con un vector válido aunque el corpus se haya ingerido sin él."""

    modelo = "embedding-fijo"
    dimensiones = 768

    async def embed(self, textos):
        vector = tuple([1.0] + [0.0] * 767)
        return [vector for _ in textos]


def _respondedor(session) -> ResponderConsulta:
    return ResponderConsulta(
        recuperador=RagSqlAlchemyRepository(session),
        consultas=ConsultaNormativaSqlAlchemyRepository(session),
        embeddings=SimulatedEmbeddingAdapter(
            modelo="gemini-embedding-001", dimensiones=768
        ),
        llm=SimulatedLLMAdapter(),
    )


@pytest.mark.rf("RF-08")
@pytest.mark.rf("RF-10")
async def test_c7_diez_preguntas_dentro_del_corpus_con_cita(
    fabrica_sesiones,
) -> None:
    """Escenario: Toda respuesta Fundamentada incluye al menos una cita"""
    async with fabrica_sesiones() as session:
        await limpiar_normativa(session)
        ingesta = await ingerir_corpus(
            session,
            SimulatedEmbeddingAdapter(
                modelo="gemini-embedding-001", dimensiones=768
            ),
        )
        await session.commit()
        assert ingesta.documentos_nuevos == 3
        assert ingesta.degradado is True

        organizacion_id = nuevo_id()
        consultas = []
        for pregunta in PREGUNTAS_DENTRO:
            resultado = await _respondedor(session).ejecutar(
                organizacion_id=organizacion_id, pregunta=pregunta
            )
            consulta = resultado.consulta
            assert consulta.estado_respuesta is EstadoRespuesta.FUNDAMENTADA
            assert consulta.respuesta and consulta.respuesta.strip()
            assert consulta.mejor_puntaje is not None
            assert consulta.mejor_puntaje > Decimal("0.75")
            assert consulta.citas
            for cita in consulta.citas:
                assert cita.titulo_documento
                assert cita.version_documento >= 1
                assert cita.articulo or cita.seccion
                assert cita.fragmento_texto.strip()
                assert cita.puntaje > Decimal("0.75")
                assert cita.puntaje <= Decimal("1")
            assert resultado.degradado_lexico is True
            assert resultado.latencia_recuperacion_ms >= 0
            assert resultado.latencia_generacion_ms >= 0
            consultas.append(consulta.id)
        await session.commit()

        recargada = await ConsultaNormativaSqlAlchemyRepository(session).obtener(
            organizacion_id, consultas[0]
        )
        assert recargada is not None
        assert recargada.estado_respuesta is EstadoRespuesta.FUNDAMENTADA
        assert recargada.citas


@pytest.mark.rf("RF-08")
async def test_c7_corpus_sin_embeddings_degrada_a_lexico(
    fabrica_sesiones,
) -> None:
    async with fabrica_sesiones() as session:
        await limpiar_normativa(session)
        await ingerir_corpus(
            session,
            SimulatedEmbeddingAdapter(
                modelo="gemini-embedding-001", dimensiones=768
            ),
        )
        await session.commit()

        resultado = await ResponderConsulta(
            recuperador=RagSqlAlchemyRepository(session),
            consultas=ConsultaNormativaSqlAlchemyRepository(session),
            embeddings=_EmbeddingFijo(),
            llm=SimulatedLLMAdapter(),
        ).ejecutar(
            organizacion_id=nuevo_id(),
            pregunta=PREGUNTAS_DENTRO[0],
        )

        assert resultado.consulta.estado_respuesta is EstadoRespuesta.FUNDAMENTADA
        assert resultado.consulta.citas
        assert resultado.degradado_lexico is True
        assert resultado.motivo_degradacion is not None
        assert "corpus_sin_embeddings" in resultado.motivo_degradacion


@pytest.mark.rf("RF-09")
async def test_c7_cuatro_preguntas_fuera_del_corpus_son_sin_fundamento(
    fabrica_sesiones,
) -> None:
    async with fabrica_sesiones() as session:
        await limpiar_normativa(session)
        await ingerir_corpus(
            session,
            SimulatedEmbeddingAdapter(
                modelo="gemini-embedding-001", dimensiones=768
            ),
        )
        await session.commit()

        organizacion_id = nuevo_id()
        for pregunta in PREGUNTAS_FUERA:
            resultado = await _respondedor(session).ejecutar(
                organizacion_id=organizacion_id, pregunta=pregunta
            )
            consulta = resultado.consulta
            assert consulta.estado_respuesta is EstadoRespuesta.SIN_FUNDAMENTO
            assert consulta.citas == ()
            assert consulta.respuesta == MENSAJE_SIN_FUNDAMENTO
            assert consulta.mejor_puntaje is None or (
                consulta.mejor_puntaje <= Decimal("0.75")
            )
        await session.commit()
