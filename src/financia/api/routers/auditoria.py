"""Router de la bitácora de solo anexado (RF-13, INV-AUD-01)."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from financia.api.deps import Actor, SesionDependencia, requiere_scope
from financia.api.schemas.auditoria import (
    RegistroAuditoriaOut,
    RegistroAuditoriaPage,
)
from financia.api.schemas.common import RESPUESTAS_ERROR
from financia.api.serializers import registro_auditoria_out
from financia.contexts.identidad_auditoria.application.consultar_auditoria import (
    ConsultarAuditoria,
)
from financia.contexts.identidad_auditoria.domain.registro_auditoria import (
    ActorTipo,
)
from financia.contexts.identidad_auditoria.infrastructure.repositories import (
    AuditoriaSqlAlchemyRepository,
)
from financia.shared.domain.errors import NoEncontradoError

router = APIRouter(prefix="/auditoria", tags=["Auditoria"])


@router.get(
    "",
    response_model=RegistroAuditoriaPage,
    summary="Consultar la bitácora de solo anexado",
    responses=RESPUESTAS_ERROR,
)
async def consultar_auditoria(
    session: SesionDependencia,
    actor: Annotated[Actor, Depends(requiere_scope("auditoria:read"))],
    entidad: Annotated[str | None, Query(max_length=50)] = None,
    entidad_id: Annotated[UUID | None, Query(alias="entidadId")] = None,
    accion: Annotated[str | None, Query(max_length=50)] = None,
    actor_tipo: Annotated[ActorTipo | None, Query(alias="actorTipo")] = None,
    desde: Annotated[datetime | None, Query()] = None,
    hasta: Annotated[datetime | None, Query()] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(alias="pageSize", ge=1, le=100)] = 20,
) -> RegistroAuditoriaPage:
    registros, total = await ConsultarAuditoria(
        AuditoriaSqlAlchemyRepository(session)
    ).ejecutar(
        organizacion_id=actor.organizacion_id,
        entidad=entidad,
        entidad_id=entidad_id,
        accion=accion,
        actor_tipo=actor_tipo.value if actor_tipo else None,
        desde=desde,
        hasta=hasta,
        page=page,
        page_size=page_size,
    )
    return RegistroAuditoriaPage(
        items=[registro_auditoria_out(registro) for registro in registros],
        page=page,
        pageSize=page_size,
        total=total,
    )


@router.get(
    "/{registroId}",
    response_model=RegistroAuditoriaOut,
    summary="Consultar un registro de auditoría",
    responses=RESPUESTAS_ERROR,
)
async def obtener_registro_auditoria(
    registroId: UUID,
    session: SesionDependencia,
    actor: Annotated[Actor, Depends(requiere_scope("auditoria:read"))],
) -> RegistroAuditoriaOut:
    registro = await AuditoriaSqlAlchemyRepository(session).obtener(
        actor.organizacion_id, registroId
    )
    if registro is None:
        raise NoEncontradoError("No existe el registro de auditoría.")
    return registro_auditoria_out(registro)
