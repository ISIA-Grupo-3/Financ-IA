"""Integración C7: versionado del corpus y citas que conservan su versión."""

from __future__ import annotations

from dataclasses import replace
from datetime import date
from uuid import uuid4

import pytest

from financia.contexts.asesoria_normativa.application.indexar_corpus import (
    IndexarCorpus,
)
from financia.contexts.asesoria_normativa.application.rag_errors import (
    VersionCorpusInvalidaError,
)
from financia.contexts.asesoria_normativa.domain.documento_fuente import (
    DocumentoFuente,
    Fragmento,
)
from financia.contexts.asesoria_normativa.infrastructure.corpus_loader import (
    CorpusLoader,
)
from financia.contexts.asesoria_normativa.infrastructure.embeddings import (
    SimulatedEmbeddingAdapter,
)
from financia.contexts.asesoria_normativa.infrastructure.repositories import (
    ConsultaNormativaSqlAlchemyRepository,
    DocumentoFuenteSqlAlchemyRepository,
)
from tests.integration.c7_helpers import (
    CORPUS,
    limpiar_normativa,
    organizacion,
)


@pytest.mark.rf("RF-10")
async def test_c7_cita_conserva_version_tras_reingesta(fabrica_sesiones) -> None:
    """Escenario: Las citas conservan la versión del corpus que las originó"""
    original = CorpusLoader(CORPUS).cargar()[0]
    embeddings = SimulatedEmbeddingAdapter(
        modelo="gemini-embedding-001", dimensiones=768
    )
    organizacion_id = organizacion()
    async with fabrica_sesiones() as session:
        await limpiar_normativa(session)
        repositorio = DocumentoFuenteSqlAlchemyRepository(session)
        await IndexarCorpus(
            repositorio=repositorio, embeddings=embeddings
        ).ejecutar([original])
        await session.commit()

        consulta = await _consultar(session, organizacion_id)
        assert consulta.citas
        cita_original = consulta.citas[0]
        assert cita_original.version_documento == 1
        texto_original = cita_original.fragmento_texto

        nuevo_documento_id = uuid4()
        fragmento_v2 = Fragmento(
            id=uuid4(),
            documento_fuente_id=nuevo_documento_id,
            orden=1,
            contenido=(
                original.fragmentos[0].contenido
                + "\n\nActualización de prueba para la versión 2."
            ),
            articulo=original.fragmentos[0].articulo,
            seccion=original.fragmentos[0].seccion,
        )
        version_2 = DocumentoFuente(
            id=nuevo_documento_id,
            titulo=original.titulo,
            tipo_fuente=original.tipo_fuente,
            version=2,
            vigente_desde=date(2026, 1, 1),
            hash_sha256="b" * 64,
            fragmentos=(fragmento_v2,),
        )
        await IndexarCorpus(
            repositorio=repositorio, embeddings=embeddings
        ).ejecutar([version_2])
        await session.commit()

        recargada = await ConsultaNormativaSqlAlchemyRepository(session).obtener(
            organizacion_id, consulta.id
        )
        assert recargada is not None
        assert recargada.citas[0].version_documento == 1
        assert recargada.citas[0].fragmento_texto == texto_original

        assert await repositorio.obtener(original.id) is not None
        assert (
            await repositorio.obtener_por_titulo_version(original.titulo, 2)
            is not None
        )


@pytest.mark.rf("RF-10")
async def test_c7_reingesta_misma_version_con_otro_hash_falla(
    fabrica_sesiones,
) -> None:
    original = CorpusLoader(CORPUS).cargar()[0]
    embeddings = SimulatedEmbeddingAdapter(
        modelo="gemini-embedding-001", dimensiones=768
    )
    async with fabrica_sesiones() as session:
        await limpiar_normativa(session)
        repositorio = DocumentoFuenteSqlAlchemyRepository(session)
        await IndexarCorpus(
            repositorio=repositorio, embeddings=embeddings
        ).ejecutar([original])
        await session.commit()

        alterado = replace(original, hash_sha256="c" * 64)
        with pytest.raises(VersionCorpusInvalidaError, match="INV-DOC-01"):
            await IndexarCorpus(
                repositorio=repositorio, embeddings=embeddings
            ).ejecutar([alterado])


async def _consultar(session, organizacion_id):
    from tests.integration.test_c7_rag import _respondedor

    resultado = await _respondedor(session).ejecutar(
        organizacion_id=organizacion_id,
        pregunta=(
            "¿Qué entidades sin ánimo de lucro pueden solicitar la "
            "calificación al régimen tributario especial?"
        ),
    )
    await session.commit()
    return resultado.consulta
