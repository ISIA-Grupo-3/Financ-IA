"""Puertos de AsistenciaIA.

La aplicación no conoce Gemini, SQLAlchemy ni GestionFondos/EjecucionGastos:
solo estos contratos. Los adaptadores viven en `infrastructure` y en la raíz de
composición de la API (E2-03).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Protocol
from uuid import UUID

from financia.contexts.asistencia_ia.application.llm_contracts import (
    ExtraccionRealizada,
    SolicitudExtraccion,
)
from financia.contexts.asistencia_ia.domain.propuesta_extraccion import (
    PropuestaExtraccion,
)
from financia.shared.domain.dinero import Dinero


class LLMProvider(Protocol):
    """Capa anticorrupción: extracción multimodal con salida validada."""

    modelo: str
    version_prompt: str
    prompt_hash: str

    async def extraer(
        self, solicitud: SolicitudExtraccion
    ) -> ExtraccionRealizada: ...


@dataclass(frozen=True, slots=True)
class GastoParaPropuesta:
    """Lectura mínima del Gasto para proponer; no expone su agregado."""

    id: UUID
    organizacion_id: UUID
    convenio_id: UUID
    rubro_id: UUID | None
    valor: Dinero
    estado: str
    propuesta_id: UUID | None
    soporte: SolicitudExtraccion | None


class GastoPropuestaPort(Protocol):
    """Puerto de lectura/vinculación del Gasto hacia EjecucionGastos."""

    async def obtener(
        self, organizacion_id: UUID, gasto_id: UUID
    ) -> GastoParaPropuesta | None: ...

    async def vincular_propuesta(
        self,
        organizacion_id: UUID,
        gasto_id: UUID,
        propuesta_id: UUID,
    ) -> None: ...


@dataclass(frozen=True, slots=True)
class SaldoRubro:
    """Lectura del Saldo disponible para el paso de verificación del flujo."""

    convenio_id: UUID
    rubro_id: UUID
    codigo: str
    nombre: str
    tope: Dinero
    ejecutado: Dinero
    saldo_disponible: Dinero
    ejecutado_administrativo: Dinero
    limite_administrativo: Dinero
    vigencia_inicio: date
    vigencia_fin: date
    version: int


class SaldoRubroPort(Protocol):
    async def obtener(
        self, organizacion_id: UUID, convenio_id: UUID, rubro_id: UUID
    ) -> SaldoRubro | None: ...


@dataclass(frozen=True, slots=True)
class RubroPropuesta:
    """Rubro con su Saldo disponible, sin importar el dominio de Fondos."""

    id: UUID
    codigo: str
    nombre: str
    saldo_disponible: Dinero


@dataclass(frozen=True, slots=True)
class ConvenioPropuesta:
    """Convenio y Rubros candidatos para la Propuesta de imputación."""

    id: UUID
    nombre: str
    rubros: tuple[RubroPropuesta, ...]

    def rubro(self, rubro_id: UUID | None) -> RubroPropuesta | None:
        if rubro_id is None:
            return None
        return next(
            (rubro for rubro in self.rubros if rubro.id == rubro_id), None
        )


class ConvenioPropuestaPort(Protocol):
    """Puerto de lectura de Convenios y saldos hacia GestionFondos."""

    async def obtener(
        self, organizacion_id: UUID, convenio_id: UUID
    ) -> ConvenioPropuesta | None: ...


class PropuestaRepository(Protocol):
    async def guardar(self, propuesta: PropuestaExtraccion) -> None: ...

    async def obtener(
        self, organizacion_id: UUID, propuesta_id: UUID
    ) -> PropuestaExtraccion | None: ...

    async def listar_por_gasto(
        self, organizacion_id: UUID, gasto_id: UUID
    ) -> list[PropuestaExtraccion]: ...
