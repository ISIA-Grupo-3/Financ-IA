"""Agregado `Usuario` (IdentidadAuditoria)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from uuid import UUID

from financia.shared.domain.ids import ahora_utc

_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class Rol(StrEnum):
    """Roles admitidos por data-model.md §4.2."""

    TESORERO = "tesorero"
    DIRECTOR = "director"
    ADMIN = "admin"


@dataclass(slots=True)
class Usuario:
    """Usuario humano de una Organización."""

    id: UUID
    organizacion_id: UUID
    nombre: str
    email: str
    rol: Rol
    activo: bool = True
    created_at: datetime = field(default_factory=ahora_utc)

    def __post_init__(self) -> None:
        self.rol = Rol(self.rol)
        if not self.nombre.strip():
            raise ValueError("El nombre del Usuario no puede estar vacío")
        if not _EMAIL.match(self.email):
            raise ValueError("El correo del Usuario no es válido")
