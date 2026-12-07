"""Esquemas de Gastos, confirmación y anulación (RF-06, RF-07, RF-14)."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field

from financia.api.schemas.common import DineroTexto, Pagina
from financia.api.schemas.convenios import SaldoRubroOut


class EstadoGastoFiltro(StrEnum):
    PROPUESTO = "Propuesto"
    CONFIRMADO = "Confirmado"
    ANULADO = "Anulado"


class ConfirmacionCreate(BaseModel):
    convenioId: UUID | None = None
    rubroId: UUID
    valor: Decimal | None = Field(
        default=None, ge=0, max_digits=14, decimal_places=2
    )
    fechaSoporte: date | None = None
    proveedorNombre: str | None = Field(default=None, max_length=200)
    proveedorNit: str | None = None
    esAdministrativo: bool | None = None


class AnulacionCreate(BaseModel):
    motivo: str = Field(min_length=1, max_length=500)


class SoporteMetaOut(BaseModel):
    id: UUID
    nombreArchivo: str
    contentType: Literal[
        "application/pdf", "image/jpeg", "image/png"
    ]
    tamanoBytes: int
    hashSha256: str
    createdAt: datetime


class CampoExtraidoOut(BaseModel):
    campo: str
    valor: Any
    confianza: float
    requiereRevision: bool = False


class PropuestaExtraccionOut(BaseModel):
    id: UUID
    gastoId: UUID
    modelo: str
    versionPrompt: str
    campos: list[CampoExtraidoOut]
    convenioPropuestoId: UUID | None = None
    convenioNombre: str | None = None
    rubroPropuestoId: UUID | None = None
    rubroCodigo: str | None = None
    rubroNombre: str | None = None
    saldoResultante: DineroTexto | None = None
    desdeCache: bool = False
    emitidaAt: datetime


class ExtraccionAceptadaOut(BaseModel):
    gastoId: UUID
    estadoExtraccion: Literal["EnProceso", "Emitida", "NoDisponible"]
    mensaje: str
    propuesta: PropuestaExtraccionOut | None = None


class GastoOut(BaseModel):
    id: UUID
    organizacionId: UUID
    convenioId: UUID
    rubroId: UUID | None = None
    propuestaId: UUID | None = None
    valor: DineroTexto
    fechaSoporte: date
    proveedorNombre: str
    proveedorNit: str
    esAdministrativo: bool
    estado: EstadoGastoFiltro
    motivoAnulacion: str | None = None
    confirmadoAt: datetime | None = None
    confirmadoPor: UUID | None = None
    anuladoAt: datetime | None = None
    anuladoPor: UUID | None = None
    createdAt: datetime
    soporte: SoporteMetaOut
    propuesta: PropuestaExtraccionOut | None = None


class GastoPage(Pagina):
    items: list[GastoOut]


class GastoConfirmadoOut(BaseModel):
    gastoId: UUID
    estado: Literal["Confirmado"] = "Confirmado"
    convenioId: UUID
    rubroId: UUID
    valor: DineroTexto
    fechaSoporte: date
    saldoRubro: SaldoRubroOut
    confirmadoAt: datetime
    confirmadoPor: UUID
    registroAuditoriaId: UUID


class GastoAnuladoOut(BaseModel):
    gastoId: UUID
    estado: Literal["Anulado"] = "Anulado"
    motivoAnulacion: str
    anuladoAt: datetime
    anuladoPor: UUID
    saldoRubro: SaldoRubroOut
    registroAuditoriaId: UUID
