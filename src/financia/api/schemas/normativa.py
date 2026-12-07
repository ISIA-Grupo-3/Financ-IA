"""Esquemas de la consulta normativa con citas verificables (RF-08/09/10)."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class ConsultaNormativaCreate(BaseModel):
    pregunta: str = Field(min_length=1, max_length=1000)
    stream: bool = False


class CitaOut(BaseModel):
    id: UUID
    documentoFuenteId: UUID
    tituloDocumento: str
    versionDocumento: int
    articulo: str | None = None
    seccion: str | None = None
    fragmentoTexto: str
    puntaje: float


class ConsultaNormativaOut(BaseModel):
    id: UUID
    organizacionId: UUID
    pregunta: str
    respuesta: str | None = None
    estadoRespuesta: str
    umbralRelevancia: float
    mejorPuntaje: float | None = None
    modelo: str
    citas: list[CitaOut]
    createdAt: datetime
