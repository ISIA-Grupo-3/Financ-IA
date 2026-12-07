"""Esquemas de la bitácora de auditoría (RF-13)."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel

from financia.api.schemas.common import Pagina


class RegistroAuditoriaOut(BaseModel):
    id: UUID
    organizacionId: UUID
    usuarioId: UUID | None = None
    actorTipo: str
    accion: str
    entidad: str
    entidadId: UUID
    cambios: dict[str, Any]
    requestId: str
    traceId: str
    ocurridoAt: datetime


class RegistroAuditoriaPage(Pagina):
    items: list[RegistroAuditoriaOut]
