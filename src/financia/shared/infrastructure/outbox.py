"""Outbox transaccional de eventos de dominio (AD-03).

El sobre completo se guarda en ``shared.outbox_eventos.payload`` en la misma
transacción del cambio de negocio. El despachador en proceso publica después;
aquí no se publica nada de forma directa.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from financia.shared.infrastructure.models import OutboxEventoModel


class OutboxRepository:
    """Anexa un sobre de evento a la bandeja transaccional."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def anexar(self, sobre: Mapping[str, Any]) -> None:
        """Persiste el sobre validando los campos obligatorios del contrato."""

        obligatorios = (
            "eventId",
            "eventType",
            "eventVersion",
            "occurredAt",
            "aggregateType",
            "aggregateId",
            "organizacionId",
            "requestId",
            "traceId",
            "payload",
        )
        faltantes = [campo for campo in obligatorios if campo not in sobre]
        if faltantes:
            raise ValueError(
                "El sobre del evento no contiene: " + ", ".join(faltantes)
            )
        ocurrido = sobre["occurredAt"]
        if isinstance(ocurrido, str):
            ocurrido = datetime.fromisoformat(ocurrido)
        self._session.add(
            OutboxEventoModel(
                event_id=UUID(str(sobre["eventId"])),
                event_type=str(sobre["eventType"]),
                event_version=int(sobre["eventVersion"]),
                aggregate_type=str(sobre["aggregateType"]),
                aggregate_id=UUID(str(sobre["aggregateId"])),
                organizacion_id=UUID(str(sobre["organizacionId"])),
                payload=dict(sobre),
                occurred_at=ocurrido,
            )
        )
        await self._session.flush()
