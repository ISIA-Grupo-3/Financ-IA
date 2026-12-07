"""Contratos del puerto `LLMProvider` (AsistenciaIA).

Son DTOs de aplicación, no agregados: describen la solicitud multimodal y la
salida estructurada que todo adaptador debe validar con Pydantic. No contienen
contenido documental persistible ni se registran en logs.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

from financia.contexts.asistencia_ia.domain.campo_extraido import CampoExtraido
from financia.shared.domain.nit import NIT

# Versión de negocio del prompt; el hash exacto lo calcula PromptLoader y se
# registra en la evidencia de cada llamada.
VERSION_PROMPT = "extraccion@1.0.0"


class ItemExtraido(BaseModel):
    """Ítem de la factura o soporte, sin reglas de imputación."""

    descripcion: str = Field(min_length=1, max_length=300)
    cantidad: Decimal | None = Field(default=None, ge=0)
    valor: Decimal | None = Field(default=None, ge=0)


class CampoTexto(BaseModel):
    valor: str
    confianza: float = Field(ge=0, le=1)


class CampoNit(CampoTexto):
    @field_validator("valor")
    @classmethod
    def _validar_nit(cls, valor: str) -> str:
        # INV-DON-01 se comparte por el shared kernel: 9 dígitos + DV módulo 11.
        return NIT.desde(valor).valor


class CampoFecha(BaseModel):
    valor: date
    confianza: float = Field(ge=0, le=1)


class CampoValor(BaseModel):
    valor: Decimal = Field(ge=0, max_digits=14, decimal_places=2)
    confianza: float = Field(ge=0, le=1)


class CampoItems(BaseModel):
    valor: list[ItemExtraido] = Field(default_factory=list)
    confianza: float = Field(ge=0, le=1)


class ExtraccionSoportada(BaseModel):
    """Salida estructurada exigida al proveedor LLM (RF-04)."""

    proveedor: CampoTexto
    nit: CampoNit
    fecha: CampoFecha
    valor: CampoValor
    items: CampoItems


@dataclass(frozen=True, slots=True)
class SolicitudExtraccion:
    """Soporte a extraer; el contenido nunca se escribe en logs."""

    contenido: bytes
    content_type: str
    nombre_archivo: str


@dataclass(frozen=True, slots=True)
class ExtraccionRealizada:
    """Resultado validado de una extracción, con trazabilidad del modelo."""

    datos: ExtraccionSoportada
    modelo: str
    version_prompt: str
    prompt_hash: str
    tokens_entrada: int | None = None
    tokens_salida: int | None = None
    desde_cache: bool = False
    latencia_ms: float = 0.0
    archivo_sha256: str = ""


class ExtraccionCacheada(BaseModel):
    """Representación serializable para la caché por sha256 del archivo."""

    datos: ExtraccionSoportada
    modelo: str
    version_prompt: str
    prompt_hash: str
    tokens_entrada: int | None = None
    tokens_salida: int | None = None
    archivo_sha256: str


@dataclass(frozen=True, slots=True)
class ResultadoPropuesta:
    """Propuesta emitida y datos de lectura para la respuesta HTTP."""

    propuesta_id: UUID
    gasto_id: UUID
    modelo: str
    version_prompt: str
    campos: tuple[CampoExtraido, ...]
    convenio_id: UUID | None
    convenio_nombre: str | None
    rubro_id: UUID | None
    rubro_codigo: str | None
    rubro_nombre: str | None
    saldo_resultante: Decimal | None
    desde_cache: bool
    emitida_at: datetime
