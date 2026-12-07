"""Integración C7: recuperación coseno con vector(768) y índice pgvector."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from uuid import uuid4

import pytest

from financia.contexts.asesoria_normativa.domain.documento_fuente import (
    DocumentoFuente,
    Fragmento,
)
from financia.contexts.asesoria_normativa.infrastructure.rag_repository import (
    RagSqlAlchemyRepository,
)
from financia.contexts.asesoria_normativa.infrastructure.repositories import (
    DocumentoFuenteSqlAlchemyRepository,
)
from tests.integration.c7_helpers import limpiar_normativa


def _vector(dimension: int) -> tuple[float, ...]:
    valores = [0.0] * 768
    valores[dimension] = 1.0
    return tuple(valores)


@pytest.mark.rf("RF-08")
async def test_c7_busqueda_vectorial_devuelve_puntaje_coseno(
    fabrica_sesiones,
) -> None:
    documento_id = uuid4()
    fragmento = Fragmento(
        id=uuid4(),
        documento_fuente_id=documento_id,
        orden=1,
        contenido=(
            "Artículo de prueba sobre el régimen tributario especial de las "
            "entidades sin ánimo de lucro."
        ),
        embedding=_vector(0),
        articulo="Art. 19",
        seccion="Libro I; p. 1",
    )
    fragmento_sin_embedding = Fragmento(
        id=uuid4(),
        documento_fuente_id=documento_id,
        orden=2,
        contenido="Fragmento ingerido sin embedding.",
        embedding=tuple([0.0] * 768),
        articulo="Art. 20",
        seccion="Libro I; p. 2",
    )
    documento = DocumentoFuente(
        id=documento_id,
        titulo="Documento vectorial de prueba",
        tipo_fuente="Ley",
        version=1,
        vigente_desde=date(2026, 1, 1),
        hash_sha256="a" * 64,
        fragmentos=(fragmento, fragmento_sin_embedding),
    )

    async with fabrica_sesiones() as session:
        await limpiar_normativa(session)
        await DocumentoFuenteSqlAlchemyRepository(session).guardar(documento)
        await session.commit()

        recuperados = await RagSqlAlchemyRepository(
            session
        ).buscar_por_embedding(_vector(0), 5)

    assert len(recuperados) == 1
    assert recuperados[0].fragmento_id == fragmento.id
    assert recuperados[0].documento_titulo == documento.titulo
    assert recuperados[0].version_documento == 1
    assert recuperados[0].puntaje > Decimal("0.99")
