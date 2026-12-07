"""Puertos de repositorio de AsistenciaIA."""

from __future__ import annotations

from typing import Protocol
from uuid import UUID

from financia.contexts.asistencia_ia.domain.propuesta_extraccion import (
    PropuestaExtraccion,
)


class PropuestaRepository(Protocol):
    async def guardar(self, propuesta: PropuestaExtraccion) -> None: ...

    async def obtener(
        self, organizacion_id: UUID, propuesta_id: UUID
    ) -> PropuestaExtraccion | None: ...

    async def listar_por_gasto(
        self, organizacion_id: UUID, gasto_id: UUID
    ) -> list[PropuestaExtraccion]: ...
