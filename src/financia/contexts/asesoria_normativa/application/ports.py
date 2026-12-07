"""Puertos de repositorio de AsesoriaNormativa."""

from __future__ import annotations

from typing import Protocol
from uuid import UUID

from financia.contexts.asesoria_normativa.domain.consulta_normativa import (
    ConsultaNormativa,
)
from financia.contexts.asesoria_normativa.domain.documento_fuente import (
    DocumentoFuente,
)


class DocumentoFuenteRepository(Protocol):
    async def guardar(self, documento: DocumentoFuente) -> None: ...

    async def obtener(
        self, documento_id: UUID, *, version: int | None = None
    ) -> DocumentoFuente | None: ...

    async def listar(self) -> list[DocumentoFuente]: ...


class ConsultaNormativaRepository(Protocol):
    async def guardar(self, consulta: ConsultaNormativa) -> None: ...

    async def obtener(
        self, organizacion_id: UUID, consulta_id: UUID
    ) -> ConsultaNormativa | None: ...
