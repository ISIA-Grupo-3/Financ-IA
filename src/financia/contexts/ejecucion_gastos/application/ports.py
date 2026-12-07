"""Puertos de repositorio y de ejecución de EjecucionGastos.

``ConvenioEjecucionPort`` es el contrato publicado de GestionFondos hacia este
contexto (E2-03): la aplicación de EjecucionGastos no importa el dominio ni la
aplicación de GestionFondos. El adaptador que lo implementa vive en la raíz de
composición de la API.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Protocol
from uuid import UUID

from financia.contexts.ejecucion_gastos.domain.dinero import Dinero
from financia.contexts.ejecucion_gastos.domain.estado_gasto import EstadoGasto
from financia.contexts.ejecucion_gastos.domain.gasto import Gasto
from financia.contexts.ejecucion_gastos.domain.soporte import DocumentoSoporte


@dataclass(frozen=True, slots=True)
class RubroReferencia:
    """Contrato publicado mínimo de un Rubro para reconstruir la Imputación."""

    id: UUID
    convenio_id: UUID
    codigo: str


@dataclass(frozen=True, slots=True)
class ConvenioReferencia:
    """Existencia y tenant de un Convenio, sin exponer su dominio."""

    id: UUID
    organizacion_id: UUID
    nombre: str


@dataclass(frozen=True, slots=True)
class RubroEjecucion:
    """Saldo y tope de un Rubro dentro del contrato de ejecución."""

    id: UUID
    codigo: str
    nombre: str
    tope: Dinero
    ejecutado: Dinero

    @property
    def saldo_disponible(self) -> Dinero:
        return self.tope.restar(self.ejecutado)


@dataclass(frozen=True, slots=True)
class ConvenioEjecucion:
    """Instantánea del Convenio usada para validar y responder la ejecución."""

    id: UUID
    organizacion_id: UUID
    monto: Dinero
    vigencia_inicio: date
    vigencia_fin: date
    porcentaje_administrativo: Decimal
    ejecutado_administrativo: Dinero
    version: int
    rubros: tuple[RubroEjecucion, ...]

    @property
    def limite_administrativo(self) -> Dinero:
        return self.monto.multiplicar_por(self.porcentaje_administrativo)

    def rubro(self, rubro_id: UUID) -> RubroEjecucion | None:
        return next(
            (rubro for rubro in self.rubros if rubro.id == rubro_id), None
        )


class RubroResolver(Protocol):
    """Puerto de lectura de Rubros de GestionFondos (E2-03)."""

    async def obtener(
        self, organizacion_id: UUID, rubro_id: UUID
    ) -> RubroReferencia | None: ...


class ConvenioResolver(Protocol):
    """Puerto de lectura de Convenios de GestionFondos (E2-03)."""

    async def obtener(
        self, organizacion_id: UUID, convenio_id: UUID
    ) -> ConvenioReferencia | None: ...


class ConvenioEjecucionPort(Protocol):
    """Valida y registra la ejecución en el agregado Convenio."""

    async def obtener(
        self, organizacion_id: UUID, convenio_id: UUID
    ) -> ConvenioEjecucion | None: ...

    async def registrar_ejecucion(
        self,
        *,
        organizacion_id: UUID,
        convenio_id: UUID,
        rubro_id: UUID,
        valor: Dinero,
        fecha_soporte: date,
        es_administrativo: bool,
    ) -> ConvenioEjecucion: ...

    async def liberar_ejecucion(
        self,
        *,
        organizacion_id: UUID,
        convenio_id: UUID,
        rubro_id: UUID,
        valor: Dinero,
        es_administrativo: bool,
    ) -> ConvenioEjecucion: ...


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
        rubro_id: UUID | None = None,
        estado: EstadoGasto | None = None,
        desde: date | None = None,
        hasta: date | None = None,
    ) -> list[Gasto]: ...


class SoporteRepository(Protocol):
    async def obtener_por_gasto(
        self, organizacion_id: UUID, gasto_id: UUID
    ) -> DocumentoSoporte | None: ...
