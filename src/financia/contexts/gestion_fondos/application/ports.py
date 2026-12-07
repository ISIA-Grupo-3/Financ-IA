"""Puertos de repositorio de GestionFondos (capa application).

Los adaptadores SQLAlchemy viven en `infrastructure`; la aplicación y la API
dependen solo de estos contratos (E2-03).
"""

from __future__ import annotations

from typing import Protocol
from uuid import UUID

from financia.contexts.gestion_fondos.domain.convenio import Convenio
from financia.contexts.gestion_fondos.domain.donante import Donante
from financia.contexts.gestion_fondos.domain.nit import NIT


class DonanteRepository(Protocol):
    async def guardar(self, donante: Donante) -> None: ...

    async def obtener(
        self, organizacion_id: UUID, donante_id: UUID
    ) -> Donante | None: ...

    async def obtener_por_nit(
        self, organizacion_id: UUID, nit: NIT
    ) -> Donante | None: ...

    async def listar(self, organizacion_id: UUID) -> list[Donante]: ...


class ConvenioRepository(Protocol):
    async def guardar(self, convenio: Convenio) -> None:
        """Persiste el agregado y aplica el bloqueo optimista por `version`."""

    async def obtener(
        self, organizacion_id: UUID, convenio_id: UUID
    ) -> Convenio | None: ...

    async def listar(self, organizacion_id: UUID) -> list[Convenio]: ...
