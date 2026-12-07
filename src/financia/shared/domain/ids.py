"""Identificadores y reloj del shared kernel."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID, uuid4


def nuevo_id() -> UUID:
    """Genera un identificador UUID v4 para un agregado o entidad."""

    return uuid4()


def ahora_utc() -> datetime:
    """Marca técnica en UTC; las fechas de negocio siguen siendo `date`."""

    return datetime.now(UTC)
