"""Puertos de repositorio de EjecucionGastos."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from financia.contexts.ejecucion_gastos.domain.estado_gasto import EstadoGasto
from financia.contexts.ejecucion_gastos.domain.gasto import Gasto
from financia.contexts.ejecucion_gastos.domain.soporte import DocumentoSoporte


@dataclass(frozen=True, slots=True)
class RubroReferencia:
    """Contrato publicado mínimo de un Rubro para reconstruir la Imputación."""

    id: UUID
    convenio_id: UUID
    codigo: str


class RubroResolver(Protocol):
    """Puerto de lectura de Rubros de GestionFondos (E2-03)."""

    async def obtener(
        self, organizacion_id: UUID, rubro_id: UUID
    ) -> RubroReferencia | None: ...


class GastoRepository(Protocol):
    async def guardar(self, gasto: Gasto) -> None:
        """Persiste el Gasto y su Soporte; valida la inmutabilidad en dominio."""

    async def obtener(
        self, organizacion_id: UUID, gasto_id: UUID
    ) -> Gasto | None: ...

    async def listar(
        self,
        organizacion_id: UUID,
        *,
        convenio_id: UUID | None = None,
        estado: EstadoGasto | None = None,
    ) -> list[Gasto]: ...


class SoporteRepository(Protocol):
    async def obtener_por_gasto(
        self, organizacion_id: UUID, gasto_id: UUID
    ) -> DocumentoSoporte | None: ...
