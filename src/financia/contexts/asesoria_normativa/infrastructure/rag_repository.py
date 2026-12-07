"""Adaptadores pgvector de recuperación del corpus normativo."""

from __future__ import annotations

from collections.abc import Sequence
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from financia.contexts.asesoria_normativa.application.ports import (
    FragmentoRecuperado,
)
from financia.contexts.asesoria_normativa.domain.documento_fuente import (
    DIMENSIONES_EMBEDDING,
)
from financia.contexts.asesoria_normativa.infrastructure.models import (
    DocumentoFuenteModel,
    FragmentoModel,
)


def _cuatro_decimales(valor: float) -> Decimal:
    acotado = min(max(float(valor), 0.0), 1.0)
    return Decimal(str(round(acotado, 4)))


class RagSqlAlchemyRepository:
    """Consulta coseno con pgvector y lectura completa para el fallback."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def buscar_por_embedding(
        self, embedding: Sequence[float], limite: int
    ) -> list[FragmentoRecuperado]:
        if limite <= 0:
            return []
        vector = [float(valor) for valor in embedding]
        similitud = (
            1 - FragmentoModel.embedding.cosine_distance(vector)
        ).label("puntaje")
        consulta = (
            select(FragmentoModel, DocumentoFuenteModel, similitud)
            .join(
                DocumentoFuenteModel,
                DocumentoFuenteModel.id == FragmentoModel.documento_fuente_id,
            )
            # Un Fragmento ingerido sin embedding queda en cero; la distancia
            # coseno de un vector nulo es NaN y no debe entrar al ranking.
            .where(
                FragmentoModel.embedding
                != [0.0] * DIMENSIONES_EMBEDDING
            )
            .order_by(similitud.desc())
            .limit(limite)
        )
        filas = (await self._session.execute(consulta)).all()
        return [
            FragmentoRecuperado(
                fragmento_id=fragmento.id,
                documento_fuente_id=documento.id,
                documento_titulo=documento.titulo,
                version_documento=documento.version,
                articulo=fragmento.articulo,
                seccion=fragmento.seccion,
                contenido=fragmento.contenido,
                puntaje=_cuatro_decimales(puntaje),
            )
            for fragmento, documento, puntaje in filas
        ]

    async def listar(self) -> list[FragmentoRecuperado]:
        consulta = (
            select(FragmentoModel, DocumentoFuenteModel)
            .join(
                DocumentoFuenteModel,
                DocumentoFuenteModel.id == FragmentoModel.documento_fuente_id,
            )
            .order_by(
                DocumentoFuenteModel.titulo,
                DocumentoFuenteModel.version,
                FragmentoModel.orden,
            )
        )
        filas = (await self._session.execute(consulta)).all()
        return [
            FragmentoRecuperado(
                fragmento_id=fragmento.id,
                documento_fuente_id=documento.id,
                documento_titulo=documento.titulo,
                version_documento=documento.version,
                articulo=fragmento.articulo,
                seccion=fragmento.seccion,
                contenido=fragmento.contenido,
            )
            for fragmento, documento in filas
        ]
