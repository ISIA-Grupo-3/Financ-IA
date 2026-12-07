"""Puertos de repositorio de RendicionCuentas."""

from __future__ import annotations

from typing import Protocol
from uuid import UUID

from financia.contexts.rendicion_cuentas.domain.informe_ejecucion import (
    InformeEjecucion,
)


class InformeRepository(Protocol):
    async def guardar(self, informe: InformeEjecucion) -> None: ...

    async def obtener(
        self, organizacion_id: UUID, informe_id: UUID
    ) -> InformeEjecucion | None: ...

    async def listar_por_convenio(
        self, organizacion_id: UUID, convenio_id: UUID
    ) -> list[InformeEjecucion]: ...
