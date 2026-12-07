"""Agregado `Organizacion` (IdentidadAuditoria): tenant dueño de los datos."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID

from financia.shared.domain.ids import ahora_utc


@dataclass(frozen=True, slots=True)
class Organizacion:
    """ESAL dueña de sus datos; materializa el shared kernel OrganizacionId."""

    id: UUID
    nombre: str
    created_at: datetime = field(default_factory=ahora_utc)

    def __post_init__(self) -> None:
        if not self.nombre.strip():
            raise ValueError("El nombre de la Organización no puede estar vacío")
