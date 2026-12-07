"""Esquemas del flujo del agente que solo propone (C8)."""

from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel

from financia.api.schemas.convenios import SaldoRubroOut
from financia.api.schemas.gastos import PropuestaExtraccionOut


class FlujoAsistenteCreate(BaseModel):
    gastoId: UUID


class PasoFlujoOut(BaseModel):
    paso: str
    estado: str
    detalle: str | None = None


class FlujoAsistenteOut(BaseModel):
    flujoId: UUID
    gastoId: UUID
    estado: str
    pasos: list[PasoFlujoOut]
    propuesta: PropuestaExtraccionOut | None = None
    saldoRubro: SaldoRubroOut | None = None
    requiereConfirmacionHumana: bool
    codigo: str | None = None
    mensaje: str | None = None
