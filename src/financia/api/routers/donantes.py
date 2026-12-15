"""Router de Donantes (RF-01)."""

from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, status

from financia.api.composition import crear_repositorio_donantes
from financia.api.deps import (
    Actor,
    SesionDependencia,
    exigir_usuario,
    requiere_scope,
)
from financia.api.schemas.common import RESPUESTAS_ERROR
from financia.api.schemas.donantes import (
    DonanteCreate,
    DonanteOut,
    DonantePage,
)
from financia.api.serializers import donante_out
from financia.contexts.gestion_fondos.application.registrar_donante import (
    RegistrarDonante,
)
from financia.shared.domain.errors import NoEncontradoError

router = APIRouter(prefix="/donantes", tags=["Donantes"])


@router.get(
    "",
    response_model=DonantePage,
    summary="Listar donantes de la organización",
    responses=RESPUESTAS_ERROR,
)
async def listar_donantes(
    session: SesionDependencia,
    actor: Annotated[Actor, Depends(requiere_scope("fondos:read"))],
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(alias="pageSize", ge=1, le=100)] = 20,
) -> DonantePage:
    donantes = await crear_repositorio_donantes(session).listar(
        actor.organizacion_id
    )
    inicio = (page - 1) * page_size
    return DonantePage(
        items=[
            donante_out(donante)
            for donante in donantes[inicio : inicio + page_size]
        ],
        page=page,
        pageSize=page_size,
        total=len(donantes),
    )


@router.post(
    "",
    response_model=DonanteOut,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar un donante con NIT válido y único",
    responses=RESPUESTAS_ERROR,
)
async def registrar_donante(
    cuerpo: DonanteCreate,
    request: Request,
    session: SesionDependencia,
    actor: Annotated[Actor, Depends(requiere_scope("fondos:write"))],
) -> DonanteOut:
    donante = await RegistrarDonante(
        crear_repositorio_donantes(session)
    ).ejecutar(
        organizacion_id=actor.organizacion_id,
        usuario_id=exigir_usuario(actor),
        nit=cuerpo.nit,
        razon_social=cuerpo.razonSocial,
        tipo_donante=cuerpo.tipoDonante,
    )
    request.state.auditoria_resumen = {
        "accion": "registrar_donante",
        "entidad": "Donante",
        "entidad_id": donante.id,
        "cambios": {
            "nit": donante.nit.valor,
            "razonSocial": donante.razon_social,
            "tipoDonante": donante.tipo_donante,
        },
    }
    return donante_out(donante)


@router.get(
    "/{donanteId}",
    response_model=DonanteOut,
    summary="Consultar un donante",
    responses=RESPUESTAS_ERROR,
)
async def obtener_donante(
    donanteId: UUID,
    session: SesionDependencia,
    actor: Annotated[Actor, Depends(requiere_scope("fondos:read"))],
) -> DonanteOut:
    donante = await crear_repositorio_donantes(session).obtener(
        actor.organizacion_id, donanteId
    )
    if donante is None:
        raise NoEncontradoError("No existe el Donante solicitado.")
    return donante_out(donante)
