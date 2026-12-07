"""Router de Informes de ejecución (RF-11, US6)."""

from __future__ import annotations

from datetime import date
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from financia.api.composition import FuenteInformeAdapter
from financia.api.deps import (
    Actor,
    IdempotencyKey,
    SesionDependencia,
    requiere_scope,
)
from financia.api.schemas.common import RESPUESTAS_ERROR
from financia.api.schemas.informes import (
    InformeConvenioCreate,
    InformeCreate,
    InformeEjecucionOut,
    InformePage,
)
from financia.api.serializers import informe_out
from financia.contexts.rendicion_cuentas.application.generar_informe import (
    GenerarInforme,
)
from financia.contexts.rendicion_cuentas.infrastructure.pdf import (
    ReportLabPdfInforme,
)
from financia.contexts.rendicion_cuentas.infrastructure.repositories import (
    InformeSqlAlchemyRepository,
)
from financia.shared.domain.errors import (
    NoEncontradoError,
    SolicitudInvalidaError,
)

router = APIRouter(prefix="/informes", tags=["Informes"])
router_convenios = APIRouter(prefix="/convenios", tags=["Informes"])


async def _emitir_informe(
    *,
    request: Request,
    response: Response,
    session: AsyncSession,
    actor: Actor,
    convenio_id: UUID,
    fecha_corte: date,
    idempotency_key: str | None,
) -> InformeEjecucionOut:
    if actor.usuario_id is None:
        raise SolicitudInvalidaError(
            "El Informe exige un usuario que lo emita."
        )
    resultado = await GenerarInforme(
        fuente=FuenteInformeAdapter(session),
        informes=InformeSqlAlchemyRepository(session),
        pdf=ReportLabPdfInforme(),
    ).ejecutar(
        organizacion_id=actor.organizacion_id,
        convenio_id=convenio_id,
        fecha_corte=fecha_corte,
        usuario_id=actor.usuario_id,
    )
    response.status_code = (
        status.HTTP_201_CREATED if resultado.creado else status.HTTP_200_OK
    )
    informe = resultado.informe
    request.state.auditoria_resumen = {
        "accion": "generar_informe",
        "entidad": "InformeEjecucion",
        "entidad_id": informe.id,
        "cambios": {
            "convenioId": str(informe.convenio_id),
            "fechaCorte": informe.fecha_corte.isoformat(),
            "total": str(informe.total),
            "hashPdf": informe.hash_pdf,
            "idempotencyKey": idempotency_key,
        },
    }
    return informe_out(informe, resultado.saldos)


@router.post(
    "",
    response_model=InformeEjecucionOut,
    status_code=status.HTTP_201_CREATED,
    summary="Generar el Informe de ejecución de un Convenio a una fecha de corte",
    responses=RESPUESTAS_ERROR,
)
async def generar_informe(
    cuerpo: InformeCreate,
    request: Request,
    response: Response,
    session: SesionDependencia,
    actor: Annotated[Actor, Depends(requiere_scope("informes:generate"))],
    idempotency_key: IdempotencyKey = None,
) -> InformeEjecucionOut:
    return await _emitir_informe(
        request=request,
        response=response,
        session=session,
        actor=actor,
        convenio_id=cuerpo.convenioId,
        fecha_corte=cuerpo.fechaCorte,
        idempotency_key=idempotency_key,
    )


@router_convenios.post(
    "/{convenioId}/informes",
    response_model=InformeEjecucionOut,
    status_code=status.HTTP_201_CREATED,
    summary="Generar el Informe de ejecución de un Convenio",
    responses=RESPUESTAS_ERROR,
)
async def generar_informe_de_convenio(
    convenioId: UUID,
    cuerpo: InformeConvenioCreate,
    request: Request,
    response: Response,
    session: SesionDependencia,
    actor: Annotated[Actor, Depends(requiere_scope("informes:generate"))],
    idempotency_key: IdempotencyKey = None,
) -> InformeEjecucionOut:
    return await _emitir_informe(
        request=request,
        response=response,
        session=session,
        actor=actor,
        convenio_id=convenioId,
        fecha_corte=cuerpo.fechaCorte,
        idempotency_key=idempotency_key,
    )


@router.get(
    "",
    response_model=InformePage,
    summary="Listar informes de ejecución",
    responses=RESPUESTAS_ERROR,
)
async def listar_informes(
    session: SesionDependencia,
    actor: Annotated[Actor, Depends(requiere_scope("informes:read"))],
    convenio_id: Annotated[UUID | None, Query(alias="convenioId")] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(alias="pageSize", ge=1, le=100)] = 20,
) -> InformePage:
    fuente = FuenteInformeAdapter(session)
    informes = await InformeSqlAlchemyRepository(session).listar(
        actor.organizacion_id, convenio_id
    )
    inicio = (page - 1) * page_size
    seleccion = informes[inicio : inicio + page_size]
    items = []
    for informe in seleccion:
        saldos = await fuente.saldos(
            actor.organizacion_id, informe.convenio_id, informe.lineas
        )
        items.append(informe_out(informe, saldos))
    return InformePage(
        items=items,
        page=page,
        pageSize=page_size,
        total=len(informes),
    )


@router.get(
    "/{informeId}",
    response_model=InformeEjecucionOut,
    summary="Consultar un informe de ejecución",
    responses=RESPUESTAS_ERROR,
)
async def obtener_informe(
    informeId: UUID,
    session: SesionDependencia,
    actor: Annotated[Actor, Depends(requiere_scope("informes:read"))],
) -> InformeEjecucionOut:
    informe = await InformeSqlAlchemyRepository(session).obtener(
        actor.organizacion_id, informeId
    )
    if informe is None:
        raise NoEncontradoError("No existe el Informe solicitado.")
    saldos = await FuenteInformeAdapter(session).saldos(
        actor.organizacion_id, informe.convenio_id, informe.lineas
    )
    return informe_out(informe, saldos)


@router.get(
    "/{informeId}/pdf",
    summary="Descargar el PDF inmutable del informe",
    responses=RESPUESTAS_ERROR,
)
async def descargar_informe_pdf(
    informeId: UUID,
    session: SesionDependencia,
    actor: Annotated[Actor, Depends(requiere_scope("informes:read"))],
) -> Response:
    informe = await InformeSqlAlchemyRepository(session).obtener(
        actor.organizacion_id, informeId
    )
    if informe is None:
        raise NoEncontradoError("No existe el Informe solicitado.")
    return Response(
        content=informe.pdf,
        media_type="application/pdf",
        headers={
            "Content-Disposition": (
                f'attachment; filename="informe-{informe.id}.pdf"'
            ),
            "X-Informe-Hash-Sha256": informe.hash_pdf,
        },
    )
