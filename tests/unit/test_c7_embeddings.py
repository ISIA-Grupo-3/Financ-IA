"""Pruebas del adaptador de embeddings y de la degradación controlada."""

from __future__ import annotations

import pytest

from financia.contexts.asesoria_normativa.application.rag_errors import (
    EmbeddingError,
)
from financia.contexts.asesoria_normativa.infrastructure.embeddings import (
    SimulatedEmbeddingAdapter,
)


@pytest.mark.rf("RF-08")
@pytest.mark.asyncio
async def test_c7_embedding_simulado_degrada_a_lexico() -> None:
    adaptador = SimulatedEmbeddingAdapter(
        modelo="gemini-embedding-001", dimensiones=768
    )

    with pytest.raises(EmbeddingError, match="recuperación léxica"):
        await adaptador.embed(["¿Qué es el RTE?"])
