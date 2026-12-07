"""Agregado `RegistroAuditoria` (IdentidadAuditoria).

INV-AUD-01: la bitácora es de solo anexado; registra quién, cuándo y qué
cambió, incluidas las propuestas del agente. El objeto es inmutable: no expone
métodos de modificación y `cambios` se guarda como mapping de solo lectura.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from types import MappingProxyType
from typing import Any
from uuid import UUID

from financia.shared.domain.ids import ahora_utc


class ActorTipo(StrEnum):
    HUMANO = "Humano"
    AGENTE = "Agente"
    SISTEMA = "Sistema"


@dataclass(frozen=True, slots=True)
class RegistroAuditoria:
    """Entrada de bitácora de solo anexado."""

    id: UUID
    organizacion_id: UUID
    accion: str
    entidad: str
    entidad_id: UUID
    actor_tipo: ActorTipo
    cambios: Mapping[str, Any]
    request_id: str
    trace_id: str
    usuario_id: UUID | None = None
    ocurrido_at: datetime = field(default_factory=ahora_utc)

    def __post_init__(self) -> None:
        object.__setattr__(self, "actor_tipo", ActorTipo(self.actor_tipo))
        if not self.accion.strip():
            raise ValueError("La acción auditada no puede estar vacía")
        if not self.entidad.strip():
            raise ValueError("La entidad auditada no puede estar vacía")
        if not self.request_id.strip() or not self.trace_id.strip():
            raise ValueError("La auditoría exige request_id y trace_id")
        object.__setattr__(
            self, "cambios", MappingProxyType(dict(self.cambios))
        )
