"""Eventos de dominio publicados por EjecucionGastos.

`GastoConfirmado` es inmutable una vez emitido: es el contrato que consume
RendicionCuentas y que se escribe en `shared.outbox_eventos` (AD-03).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from uuid import UUID

from financia.shared.domain.ids import ahora_utc, nuevo_id


@dataclass(frozen=True, slots=True)
class GastoConfirmado:
    """Evento `GastoConfirmado` con los datos necesarios para rendir cuentas."""

    gasto_id: UUID
    organizacion_id: UUID
    convenio_id: UUID
    rubro_id: UUID | None
    rubro_codigo: str
    valor: str
    fecha_soporte: date
    es_administrativo: bool
    confirmado_por: UUID
    ocurrido_at: datetime
    event_id: UUID = field(default_factory=nuevo_id)

    @classmethod
    def crear(
        cls,
        *,
        gasto_id: UUID,
        organizacion_id: UUID,
        convenio_id: UUID,
        rubro_id: UUID | None,
        rubro_codigo: str,
        valor: str,
        fecha_soporte: date,
        es_administrativo: bool,
        confirmado_por: UUID,
        ocurrido_at: datetime | None = None,
    ) -> GastoConfirmado:
        return cls(
            gasto_id=gasto_id,
            organizacion_id=organizacion_id,
            convenio_id=convenio_id,
            rubro_id=rubro_id,
            rubro_codigo=rubro_codigo,
            valor=valor,
            fecha_soporte=fecha_soporte,
            es_administrativo=es_administrativo,
            confirmado_por=confirmado_por,
            ocurrido_at=ocurrido_at or ahora_utc(),
        )


@dataclass(frozen=True, slots=True)
class GastoAnulado:
    """Evento que habilita la liberación de saldo del Rubro (INV-GAS-02)."""

    gasto_id: UUID
    organizacion_id: UUID
    convenio_id: UUID
    rubro_id: UUID | None
    rubro_codigo: str
    valor: str
    es_administrativo: bool
    motivo: str
    anulado_por: UUID
    ocurrido_at: datetime
    event_id: UUID = field(default_factory=nuevo_id)
