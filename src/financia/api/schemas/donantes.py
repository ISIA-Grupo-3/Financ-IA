"""Esquemas de Donantes (RF-01)."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from financia.api.schemas.common import Pagina


class DonanteCreate(BaseModel):
    nit: str = Field(min_length=1, max_length=20)
    razonSocial: str = Field(min_length=1, max_length=200)
    tipoDonante: str = Field(min_length=1, max_length=50)


class DonanteOut(BaseModel):
    id: UUID
    organizacionId: UUID
    nit: str
    razonSocial: str
    tipoDonante: str
    createdAt: datetime


class DonantePage(Pagina):
    items: list[DonanteOut]
