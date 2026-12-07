"""Caso de uso: consultar la bitácora de solo anexado (RF-13)."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from financia.contexts.identidad_auditoria.application.ports import (
    AuditoriaRepository,
)
from financia.contexts.identidad_auditoria.domain.registro_auditoria import (
    RegistroAuditoria,
)


class ConsultarAuditoria:
    """Filtra la bitácora por organización, entidad, acción y fechas."""

    def __init__(self, auditoria: AuditoriaRepository) -> None:
        self._auditoria = auditoria

    async def ejecutar(
        self,
        *,
        organizacion_id: UUID,
        entidad: str | None = None,
        entidad_id: UUID | None = None,
        accion: str | None = None,
        actor_tipo: str | None = None,
        desde: datetime | None = None,
        hasta: datetime | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[RegistroAuditoria], int]:
        total = await self._auditoria.contar(
            organizacion_id,
            entidad=entidad,
            entidad_id=entidad_id,
            accion=accion,
            actor_tipo=actor_tipo,
            desde=desde,
            hasta=hasta,
        )
        registros = await self._auditoria.listar(
            organizacion_id,
            entidad=entidad,
            entidad_id=entidad_id,
            accion=accion,
            actor_tipo=actor_tipo,
            desde=desde,
            hasta=hasta,
            limite=page_size,
            offset=(page - 1) * page_size,
        )
        return registros, total
