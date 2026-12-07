"""Utilidades compartidas de las pruebas de integración C7."""

from __future__ import annotations

from pathlib import Path
from uuid import UUID

from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from financia.contexts.asesoria_normativa.application.indexar_corpus import (
    IndexarCorpus,
    ResultadoIngesta,
)
from financia.contexts.asesoria_normativa.application.ports import (
    EmbeddingProvider,
)
from financia.contexts.asesoria_normativa.infrastructure.corpus_loader import (
    CorpusLoader,
)
from financia.contexts.asesoria_normativa.infrastructure.models import (
    CitaModel,
    ConsultaNormativaModel,
    DocumentoFuenteModel,
    FragmentoModel,
)
from financia.contexts.asesoria_normativa.infrastructure.repositories import (
    DocumentoFuenteSqlAlchemyRepository,
)
from financia.shared.domain.ids import nuevo_id

RAIZ = Path(__file__).resolve().parents[2]
CORPUS = RAIZ / "corpus"
ORGANIZACION_ID = UUID("11111111-1111-1111-1111-111111111111")
USUARIO_ID = UUID("22222222-2222-2222-2222-222222222222")


async def limpiar_normativa(session: AsyncSession) -> None:
    await session.execute(delete(CitaModel))
    await session.execute(delete(ConsultaNormativaModel))
    await session.execute(delete(FragmentoModel))
    await session.execute(delete(DocumentoFuenteModel))
    await session.commit()


async def ingerir_corpus(
    session: AsyncSession,
    embeddings: EmbeddingProvider,
) -> ResultadoIngesta:
    return await IndexarCorpus(
        repositorio=DocumentoFuenteSqlAlchemyRepository(session),
        embeddings=embeddings,
    ).ejecutar(CorpusLoader(CORPUS).cargar())


def organizacion() -> UUID:
    return nuevo_id()


__all__ = [
    "CORPUS",
    "ORGANIZACION_ID",
    "RAIZ",
    "USUARIO_ID",
    "ingerir_corpus",
    "limpiar_normativa",
    "organizacion",
]
