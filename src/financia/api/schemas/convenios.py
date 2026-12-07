"""Esquemas de Convenios y Rubros (RF-02, RF-05, RF-15)."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field

from financia.api.schemas.common import DineroTexto, Pagina


class RubroCreate(BaseModel):
    codigo: str = Field(min_length=1, max_length=30)
    nombre: str = Field(min_length=1, max_length=200)
    tope: Decimal = Field(ge=0, max_digits=14, decimal_places=2)


class ConvenioCreate(BaseModel):
    donanteId: UUID
    nombre: str = Field(min_length=1, max_length=200)
    monto: Decimal = Field(ge=0, max_digits=14, decimal_places=2)
    vigenciaInicio: date
    vigenciaFin: date
    porcentajeAdministrativo: Decimal = Field(
        default=Decimal("0.10"), ge=0, le=1
    )
    rubros: list[RubroCreate] = Field(min_length=1)


class RubroOut(BaseModel):
    id: UUID
    codigo: str
    nombre: str
    tope: DineroTexto
    ejecutado: DineroTexto
    saldoDisponible: DineroTexto


class ConvenioOut(BaseModel):
    id: UUID
    organizacionId: UUID
    donanteId: UUID
    nombre: str
    monto: DineroTexto
    vigenciaInicio: date
    vigenciaFin: date
    porcentajeAdministrativo: float
    ejecutadoAdministrativo: DineroTexto
    limiteAdministrativo: DineroTexto
    rubros: list[RubroOut]
    version: int
    createdAt: datetime


class ConvenioPage(Pagina):
    items: list[ConvenioOut]


class SaldoRubroOut(BaseModel):
    convenioId: UUID
    rubroId: UUID
    codigo: str
    nombre: str
    tope: DineroTexto
    ejecutado: DineroTexto
    saldoDisponible: DineroTexto
    ejecutadoAdministrativo: DineroTexto
    limiteAdministrativo: DineroTexto
    vigenciaInicio: date
    vigenciaFin: date
    version: int
