"""Esquemas del Informe de ejecución (RF-11)."""

from __future__ import annotations

from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel

from financia.api.schemas.common import DineroTexto, Pagina


class InformeCreate(BaseModel):
    convenioId: UUID
    fechaCorte: date


class InformeConvenioCreate(BaseModel):
    fechaCorte: date


class LineaInformeOut(BaseModel):
    id: UUID
    gastoId: UUID
    rubroId: UUID
    fechaSoporte: date
    valor: DineroTexto
    proveedorNombre: str
    proveedorNit: str
    soporteId: UUID
    soporteNombreArchivo: str
    soporteHashSha256: str


class SaldoInformeOut(BaseModel):
    convenioId: UUID
    rubroId: UUID
    codigo: str
    nombre: str
    tope: DineroTexto
    ejecutadoHastaCorte: DineroTexto
    saldoDisponible: DineroTexto


class InformeEjecucionOut(BaseModel):
    id: UUID
    organizacionId: UUID
    convenioId: UUID
    fechaCorte: date
    total: DineroTexto
    estado: str
    hashPdf: str
    emitidoAt: datetime
    lineas: list[LineaInformeOut]
    saldos: list[SaldoInformeOut]
    pdfUrl: str


class InformePage(Pagina):
    items: list[InformeEjecucionOut]
