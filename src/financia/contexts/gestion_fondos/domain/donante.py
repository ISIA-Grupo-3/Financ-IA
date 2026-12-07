"""Agregado `Donante` (GestionFondos).

INV-DON-01: el NIT es único por organización y tiene dígito de verificación
válido (módulo 11). La unicidad se garantiza con el objeto de valor `NIT`, el
repositorio y la restricción `(organizacion_id, nit)` de la base.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID

from financia.contexts.gestion_fondos.domain.nit import NIT
from financia.shared.domain.ids import ahora_utc


@dataclass(slots=True)
class Donante:
    """Persona u organización que entrega recursos bajo un Convenio."""

    id: UUID
    organizacion_id: UUID
    nit: NIT
    razon_social: str
    tipo_donante: str
    creado_por: UUID
    creado_at: datetime = field(default_factory=ahora_utc)

    def __post_init__(self) -> None:
        if not self.razon_social.strip():
            raise ValueError("La razón social del Donante no puede estar vacía")
        if not self.tipo_donante.strip():
            raise ValueError("El tipo de Donante no puede estar vacío")

    def __str__(self) -> str:
        return f"Donante({self.razon_social}, NIT {self.nit})"
