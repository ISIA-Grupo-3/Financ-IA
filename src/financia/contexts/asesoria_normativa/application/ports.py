"""Puertos de AsesoriaNormativa.

La aplicación no conoce Gemini, pgvector ni SQLAlchemy: solo estos contratos.
Los adaptadores viven en `infrastructure` y se conectan en la raíz de
composición de la API (E2-03).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol
from uuid import UUID

from financia.contexts.asesoria_normativa.domain.consulta_normativa import (
    ConsultaNormativa,
)
from financia.contexts.asesoria_normativa.domain.documento_fuente import (
    DocumentoFuente,
)


@dataclass(frozen=True, slots=True)
class FragmentoRecuperado:
    """Proyección de un Fragmento con su documento y su puntaje de relevancia."""

    fragmento_id: UUID
    documento_fuente_id: UUID
    documento_titulo: str
    version_documento: int
    articulo: str | None
    seccion: str | None
    contenido: str
    puntaje: Decimal = Decimal("0")


class EmbeddingProvider(Protocol):
    """Puerto de embeddings; el adaptador real usa Google AI Studio."""

    modelo: str
    dimensiones: int

    async def embed(self, textos: Sequence[str]) -> list[tuple[float, ...]]: ...


class RecuperadorFragmentos(Protocol):
    """Búsqueda vectorial y lectura completa para la degradación léxica."""

    async def buscar_por_embedding(
        self, embedding: Sequence[float], limite: int
    ) -> list[FragmentoRecuperado]: ...

    async def listar(self) -> list[FragmentoRecuperado]: ...


class LLMProvider(Protocol):
    """Generación de la respuesta normativa anclada a los Fragmentos."""

    modelo: str
    version_prompt: str

    async def generar(
        self,
        *,
        pregunta: str,
        fragmentos: Sequence[FragmentoRecuperado],
    ) -> str: ...


class DocumentoFuenteRepository(Protocol):
    async def guardar(self, documento: DocumentoFuente) -> None: ...

    async def obtener(
        self, documento_id: UUID, *, version: int | None = None
    ) -> DocumentoFuente | None: ...

    async def obtener_por_titulo_version(
        self, titulo: str, version: int
    ) -> DocumentoFuente | None: ...

    async def listar(self) -> list[DocumentoFuente]: ...


class ConsultaNormativaRepository(Protocol):
    async def guardar(self, consulta: ConsultaNormativa) -> None: ...

    async def obtener(
        self, organizacion_id: UUID, consulta_id: UUID
    ) -> ConsultaNormativa | None: ...
