"""Router de Convenios y saldos por Rubro (RF-02, RF-05, RF-15)."""

from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, status

from financia.api.deps import Actor, SesionDependencia, requiere_scope
from financia.api.schemas.common import RESPUESTAS_ERROR
from financia.api.schemas.convenios import (
    ConvenioCreate,
    ConvenioOut,
    ConvenioPage,
    SaldoRubroOut,
)
from financia.api.serializers import convenio_out, saldo_rubro_out
from financia.contexts.gestion_fondos.application.registrar_convenio import (
    RegistrarConvenio,
    RubroSolicitado,
)
from financia.contexts.gestion_fondos.infrastructure.repositories import (
    ConvenioSqlAlchemyRepository,
    DonanteSqlAlchemyRepository,
)
from financia.shared.domain.errors import NoEncontradoError

router = APIRouter(prefix="/convenios", tags=["Convenios"])


@router.get(
    "",
    response_model=ConvenioPage,
    summary="Listar convenios de la organización",
    responses=RESPUESTAS_ERROR,
)
async def listar_convenios(
    request: Request,
    session: SesionDependencia,
    actor: Annotated[Actor, Depends(requiere_scope("fondos:read"))],
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(alias="pageSize", ge=1, le=100)] = 20,
) -> ConvenioPage:
    convenios = await ConvenioSqlAlchemyRepository(session).listar(
        actor.organizacion_id
    )
    inicio = (page - 1) * page_size
    seleccion = convenios[inicio : inicio + page_size]
    return ConvenioPage(
        items=[await convenio_out(session, convenio) for convenio in seleccion],
        page=page,
        pageSize=page_size,
        total=len(convenios),
    )


@router.post(
    "",
    response_model=ConvenioOut,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar un convenio con rubros y topes",
    responses=RESPUESTAS_ERROR,
)
async def registrar_convenio(
    cuerpo: ConvenioCreate,
    request: Request,
    session: SesionDependencia,
    actor: Annotated[Actor, Depends(requiere_scope("fondos:write"))],
) -> ConvenioOut:
    convenio = await RegistrarConvenio(
        convenios=ConvenioSqlAlchemyRepository(session),
        donantes=DonanteSqlAlchemyRepository(session),
    ).ejecutar(
        organizacion_id=actor.organizacion_id,
        usuario_id=actor.usuario_id,
        donante_id=cuerpo.donanteId,
        nombre=cuerpo.nombre,
        monto=cuerpo.monto,
        vigencia_inicio=cuerpo.vigenciaInicio,
        vigencia_fin=cuerpo.vigenciaFin,
        porcentaje_administrativo=cuerpo.porcentajeAdministrativo,
        rubros=[
            RubroSolicitado(
                codigo=rubro.codigo,
                nombre=rubro.nombre,
                tope=rubro.tope,
            )
            for rubro in cuerpo.rubros
        ],
    )
    request.state.auditoria_resumen = {
        "accion": "registrar_convenio",
        "entidad": "Convenio",
        "entidad_id": convenio.id,
        "cambios": {
            "nombre": convenio.nombre,
            "monto": str(convenio.monto),
            "vigenciaInicio": convenio.vigencia.inicio.isoformat(),
            "vigenciaFin": convenio.vigencia.fin.isoformat(),
            "rubros": [rubro.codigo for rubro in convenio.rubros],
        },
    }
    return await convenio_out(session, convenio)


@router.get(
    "/{convenioId}",
    response_model=ConvenioOut,
    summary="Consultar un convenio con rubros y saldos",
    responses=RESPUESTAS_ERROR,
)
async def obtener_convenio(
    convenioId: UUID,
    session: SesionDependencia,
    actor: Annotated[Actor, Depends(requiere_scope("fondos:read"))],
) -> ConvenioOut:
    convenio = await ConvenioSqlAlchemyRepository(session).obtener(
        actor.organizacion_id, convenioId
    )
    if convenio is None:
        raise NoEncontradoError("No existe el Convenio solicitado.")
    return await convenio_out(session, convenio)


@router.get(
    "/{convenioId}/rubros/{rubroId}/saldo",
    response_model=SaldoRubroOut,
    summary="Consultar el saldo disponible de un rubro",
    responses=RESPUESTAS_ERROR,
)
async def consultar_saldo_rubro(
    convenioId: UUID,
    rubroId: UUID,
    session: SesionDependencia,
    actor: Annotated[Actor, Depends(requiere_scope("fondos:read"))],
) -> SaldoRubroOut:
    convenio = await ConvenioSqlAlchemyRepository(session).obtener(
        actor.organizacion_id, convenioId
    )
    if convenio is None:
        raise NoEncontradoError("No existe el Convenio solicitado.")
    rubro = next(
        (item for item in convenio.rubros if item.id == rubroId), None
    )
    if rubro is None:
        raise NoEncontradoError("No existe el Rubro solicitado.")
    return saldo_rubro_out(convenio, rubro)
