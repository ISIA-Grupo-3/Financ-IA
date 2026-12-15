"""Router de Gastos: registro, consulta, confirmación y anulación.

La Confirmación y la anulación se ejecutan en la transacción que el middleware
de auditoría confirma; el evento ``GastoConfirmado`` se guarda en el outbox en
esa misma transacción (AD-03, AD-06).
"""

from __future__ import annotations

import hashlib
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    Query,
    Request,
    UploadFile,
    status,
)
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from financia.api.composition import (
    AsistenciaConvenioAdapter,
    AsistenciaGastoAdapter,
    ConvenioEjecucionAdapter,
    ConvenioResolverAdapter,
    crear_repositorio_gastos,
    crear_repositorio_propuestas,
    crear_rubro_resolver,
    resumen_propuesta,
)
from financia.api.deps import (
    Actor,
    IdempotencyKey,
    LLMDependencia,
    SesionDependencia,
    exigir_usuario,
    requiere_scope,
)
from financia.api.schemas.common import RESPUESTAS_ERROR
from financia.api.schemas.convenios import SaldoRubroOut
from financia.api.schemas.gastos import (
    AnulacionCreate,
    CampoExtraidoOut,
    ConfirmacionCreate,
    EstadoGastoFiltro,
    ExtraccionAceptadaOut,
    GastoAnuladoOut,
    GastoConfirmadoOut,
    GastoOut,
    GastoPage,
    PropuestaExtraccionOut,
)
from financia.api.serializers import gasto_out
from financia.contexts.asistencia_ia.application.extraer_soporte import (
    ExtraerSoporte,
)
from financia.contexts.asistencia_ia.application.ports import LLMProvider
from financia.contexts.asistencia_ia.application.proponer_imputacion import (
    ProponerImputacion,
)
from financia.contexts.ejecucion_gastos.application.anular_gasto import (
    AnularGasto,
)
from financia.contexts.ejecucion_gastos.application.confirmar_gasto import (
    ConfirmarGasto,
    CorreccionConfirmacion,
)
from financia.contexts.ejecucion_gastos.application.ports import (
    ConvenioEjecucion,
)
from financia.contexts.ejecucion_gastos.application.registrar_gasto import (
    RegistrarGasto,
)
from financia.contexts.ejecucion_gastos.domain.estado_gasto import EstadoGasto
from financia.contexts.ejecucion_gastos.domain.gasto import Gasto
from financia.contexts.ejecucion_gastos.domain.soporte import (
    TAMANO_MAXIMO_SOPORTE,
)
from financia.shared.domain.errors import (
    NoAutenticadoError,
    NoEncontradoError,
    SoporteInvalidoError,
)
from financia.shared.domain.ids import nuevo_id
from financia.shared.infrastructure.idempotency import (
    IdempotencyService,
    hash_solicitud,
)
from financia.shared.infrastructure.outbox import OutboxRepository

router = APIRouter(prefix="/gastos", tags=["Gastos"])


def _rubro_confirmado(gasto: Gasto) -> UUID:
    """Narrowing tipado: un Gasto Confirmado/Anulado siempre tiene Rubro."""

    if gasto.rubro_id is None:
        raise NoEncontradoError("El Gasto confirmado no tiene Rubro asignado.")
    return gasto.rubro_id


def _confirmacion_de(gasto: Gasto) -> tuple[datetime, UUID]:
    """Narrowing tipado: un Gasto Confirmado tiene fecha y confirmador."""

    if gasto.confirmado_at is None or gasto.confirmado_por is None:
        raise NoEncontradoError("El Gasto confirmado está incompleto.")
    return gasto.confirmado_at, gasto.confirmado_por


def _anulacion_de(gasto: Gasto) -> tuple[str, datetime, UUID]:
    """Narrowing tipado: un Gasto Anulado tiene motivo, fecha y anulador."""

    if (
        gasto.motivo_anulacion is None
        or gasto.anulado_at is None
        or gasto.anulado_por is None
    ):
        raise NoEncontradoError("El Gasto anulado está incompleto.")
    return gasto.motivo_anulacion, gasto.anulado_at, gasto.anulado_por


def _saldo(
    convenio: ConvenioEjecucion, rubro_id: UUID
) -> SaldoRubroOut:
    rubro = convenio.rubro(rubro_id)
    if rubro is None:
        raise NoEncontradoError("No existe el Rubro en el Convenio.")
    return SaldoRubroOut(
        convenioId=convenio.id,
        rubroId=rubro.id,
        codigo=rubro.codigo,
        nombre=rubro.nombre,
        tope=str(rubro.tope),
        ejecutado=str(rubro.ejecutado),
        saldoDisponible=str(rubro.saldo_disponible),
        ejecutadoAdministrativo=str(convenio.ejecutado_administrativo),
        limiteAdministrativo=str(convenio.limite_administrativo),
        vigenciaInicio=convenio.vigencia_inicio,
        vigenciaFin=convenio.vigencia_fin,
        version=convenio.version,
    )


async def _revisar_idempotencia(
    *,
    request: Request,
    session: AsyncSession,
    actor: Actor,
    clave: str | None,
    endpoint: str,
    request_hash: str,
):
    if clave is None:
        return None
    if actor.usuario_id is None:
        raise NoAutenticadoError(
            "Idempotency-Key exige la cabecera X-User-Id."
        )
    return await IdempotencyService(session).buscar(
        organizacion_id=actor.organizacion_id,
        clave=clave,
        endpoint=endpoint,
        request_hash=request_hash,
    )


async def _guardar_idempotencia(
    *,
    session: AsyncSession,
    actor: Actor,
    clave: str | None,
    endpoint: str,
    request_hash: str,
    status_code: int,
    body: dict,
) -> None:
    if clave is None:
        return
    if actor.usuario_id is None:
        raise NoAutenticadoError(
            "Idempotency-Key exige la cabecera X-User-Id."
        )
    await IdempotencyService(session).guardar(
        organizacion_id=actor.organizacion_id,
        usuario_id=actor.usuario_id,
        clave=clave,
        endpoint=endpoint,
        request_hash=request_hash,
        status=status_code,
        body=body,
    )


def _respuesta_guardada(respuesta) -> JSONResponse:
    return JSONResponse(
        status_code=respuesta.status, content=respuesta.body
    )


@router.get(
    "",
    response_model=GastoPage,
    summary="Listar gastos con filtros",
    responses=RESPUESTAS_ERROR,
)
async def listar_gastos(
    session: SesionDependencia,
    actor: Annotated[Actor, Depends(requiere_scope("gastos:read"))],
    convenio_id: Annotated[UUID | None, Query(alias="convenioId")] = None,
    rubro_id: Annotated[UUID | None, Query(alias="rubroId")] = None,
    estado: Annotated[EstadoGastoFiltro | None, Query()] = None,
    desde: Annotated[date | None, Query()] = None,
    hasta: Annotated[date | None, Query()] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(alias="pageSize", ge=1, le=100)] = 20,
) -> GastoPage:
    gastos = await crear_repositorio_gastos(session).listar(
        actor.organizacion_id,
        convenio_id=convenio_id,
        rubro_id=rubro_id,
        estado=EstadoGasto(estado.value) if estado else None,
        desde=desde,
        hasta=hasta,
    )
    inicio = (page - 1) * page_size
    seleccion = gastos[inicio : inicio + page_size]
    return GastoPage(
        items=[await gasto_out(session, gasto) for gasto in seleccion],
        page=page,
        pageSize=page_size,
        total=len(gastos),
    )


async def registrar_gasto_desde_soporte(
    *,
    request: Request,
    session: AsyncSession,
    actor: Actor,
    soporte: UploadFile,
    convenio_id: UUID,
    valor: Decimal,
    fecha_soporte: date,
    proveedor_nombre: str,
    proveedor_nit: str,
    rubro_id: UUID | None,
    es_administrativo: bool,
    idempotency_key: str | None,
    accion: str = "registrar_gasto",
) -> GastoOut | JSONResponse:
    """Crea el Gasto Propuesto y su Soporte; reutilizado por /gastos y /soportes."""

    contenido = await soporte.read(TAMANO_MAXIMO_SOPORTE + 1)
    if not contenido or len(contenido) > TAMANO_MAXIMO_SOPORTE:
        raise SoporteInvalidoError(
            "El soporte debe ser PDF, JPG o PNG y no superar 10 MB."
        )
    request_hash = hash_solicitud(
        {
            "convenioId": str(convenio_id),
            "rubroId": str(rubro_id) if rubro_id else None,
            "valor": str(valor),
            "fechaSoporte": fecha_soporte.isoformat(),
            "proveedorNombre": proveedor_nombre,
            "proveedorNit": proveedor_nit,
            "esAdministrativo": es_administrativo,
            "soporte": hashlib.sha256(contenido).hexdigest(),
        }
    )
    endpoint = f"POST {request.url.path}"
    guardada = await _revisar_idempotencia(
        request=request,
        session=session,
        actor=actor,
        clave=idempotency_key,
        endpoint=endpoint,
        request_hash=request_hash,
    )
    if guardada is not None:
        request.state.auditoria_resumen = None
        return _respuesta_guardada(guardada)

    gasto = await RegistrarGasto(
        gastos=crear_repositorio_gastos(session),
        convenios=ConvenioResolverAdapter(session),
        rubros=crear_rubro_resolver(session),
    ).ejecutar(
        organizacion_id=actor.organizacion_id,
        usuario_id=exigir_usuario(actor),
        convenio_id=convenio_id,
        rubro_id=rubro_id,
        valor=valor,
        fecha_soporte=fecha_soporte,
        proveedor_nombre=proveedor_nombre,
        proveedor_nit=proveedor_nit,
        es_administrativo=es_administrativo,
        nombre_archivo=(soporte.filename or "soporte")[:255],
        content_type=soporte.content_type,
        contenido=contenido,
    )
    salida = await gasto_out(session, gasto)
    await _guardar_idempotencia(
        session=session,
        actor=actor,
        clave=idempotency_key,
        endpoint=endpoint,
        request_hash=request_hash,
        status_code=status.HTTP_201_CREATED,
        body=salida.model_dump(mode="json"),
    )
    request.state.auditoria_resumen = {
        "accion": accion,
        "entidad": "Gasto",
        "entidad_id": gasto.id,
        "cambios": {
            "estado": gasto.estado.value,
            "convenioId": str(gasto.convenio_id),
            "rubroId": str(gasto.rubro_id) if gasto.rubro_id else None,
            "valor": str(gasto.valor),
            "fechaSoporte": gasto.fecha_soporte.isoformat(),
            "esAdministrativo": gasto.es_administrativo,
        },
    }
    return salida


@router.post(
    "",
    response_model=GastoOut,
    status_code=status.HTTP_201_CREATED,
    summary="Cargar soporte y crear un gasto en estado Propuesto",
    responses=RESPUESTAS_ERROR,
)
async def registrar_gasto(
    request: Request,
    session: SesionDependencia,
    actor: Annotated[Actor, Depends(requiere_scope("gastos:propose"))],
    soporte: Annotated[UploadFile, File()],
    convenioId: Annotated[UUID, Form()],
    valor: Annotated[Decimal, Form(ge=0)],
    fechaSoporte: Annotated[date, Form()],
    proveedorNombre: Annotated[str, Form(max_length=200)],
    proveedorNit: Annotated[str, Form()],
    rubroId: Annotated[UUID | None, Form()] = None,
    esAdministrativo: Annotated[bool, Form()] = False,
    idempotency_key: IdempotencyKey = None,
) -> GastoOut | JSONResponse:
    return await registrar_gasto_desde_soporte(
        request=request,
        session=session,
        actor=actor,
        soporte=soporte,
        convenio_id=convenioId,
        valor=valor,
        fecha_soporte=fechaSoporte,
        proveedor_nombre=proveedorNombre,
        proveedor_nit=proveedorNit,
        rubro_id=rubroId,
        es_administrativo=esAdministrativo,
        idempotency_key=idempotency_key,
    )


@router.get(
    "/{gastoId}",
    response_model=GastoOut,
    summary="Consultar un gasto, su soporte y su propuesta",
    responses=RESPUESTAS_ERROR,
)
async def obtener_gasto(
    gastoId: UUID,
    session: SesionDependencia,
    actor: Annotated[Actor, Depends(requiere_scope("gastos:read"))],
) -> GastoOut:
    gasto = await crear_repositorio_gastos(session).obtener(
        actor.organizacion_id, gastoId
    )
    if gasto is None:
        raise NoEncontradoError("No existe el Gasto solicitado.")
    return await gasto_out(session, gasto)


async def _ejecutar_propuesta(
    *,
    gasto_id: UUID,
    request: Request,
    session: AsyncSession,
    actor: Actor,
    proveedor_llm: LLMProvider,
) -> PropuestaExtraccionOut:
    """Extrae, propone y registra la auditoría sin confirmar el Gasto."""

    resultado = await ProponerImputacion(
        extraer=ExtraerSoporte(proveedor_llm),
        gastos=AsistenciaGastoAdapter(session),
        convenios=AsistenciaConvenioAdapter(session),
        propuestas=crear_repositorio_propuestas(session),
    ).ejecutar(
        organizacion_id=actor.organizacion_id,
        gasto_id=gasto_id,
    )
    salida = PropuestaExtraccionOut(
        id=resultado.propuesta_id,
        gastoId=resultado.gasto_id,
        modelo=resultado.modelo,
        versionPrompt=resultado.version_prompt,
        campos=[
            CampoExtraidoOut(
                campo=campo.campo,
                valor=campo.valor,
                confianza=float(campo.confianza.valor),
                requiereRevision=campo.requiere_revision,
            )
            for campo in resultado.campos
        ],
        convenioPropuestoId=resultado.convenio_id,
        convenioNombre=resultado.convenio_nombre,
        rubroPropuestoId=resultado.rubro_id,
        rubroCodigo=resultado.rubro_codigo,
        rubroNombre=resultado.rubro_nombre,
        saldoResultante=(
            f"{resultado.saldo_resultante:.2f}"
            if resultado.saldo_resultante is not None
            else None
        ),
        desdeCache=resultado.desde_cache,
        emitidaAt=resultado.emitida_at,
    )
    request.state.auditoria_resumen = {
        "accion": "proponer_imputacion",
        "entidad": "PropuestaExtraccion",
        "entidad_id": resultado.propuesta_id,
        "cambios": {
            "gastoId": str(resultado.gasto_id),
            "modelo": resultado.modelo,
            "versionPrompt": resultado.version_prompt,
            "convenioPropuestoId": (
                str(resultado.convenio_id)
                if resultado.convenio_id is not None
                else None
            ),
            "rubroPropuestoId": (
                str(resultado.rubro_id)
                if resultado.rubro_id is not None
                else None
            ),
            "saldoResultante": (
                f"{resultado.saldo_resultante:.2f}"
                if resultado.saldo_resultante is not None
                else None
            ),
            "confianzas": {
                campo.campo: float(campo.confianza.valor)
                for campo in resultado.campos
            },
            "efectoContable": "ninguno",
        },
    }
    return salida


@router.post(
    "/{gastoId}/extraccion",
    response_model=ExtraccionAceptadaOut,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Solicitar o reintentar la extracción del soporte",
    responses=RESPUESTAS_ERROR,
)
async def solicitar_extraccion(
    gastoId: UUID,
    request: Request,
    session: SesionDependencia,
    actor: Annotated[Actor, Depends(requiere_scope("gastos:propose"))],
    proveedor_llm: LLMDependencia,
) -> ExtraccionAceptadaOut:
    propuesta = await _ejecutar_propuesta(
        gasto_id=gastoId,
        request=request,
        session=session,
        actor=actor,
        proveedor_llm=proveedor_llm,
    )
    return ExtraccionAceptadaOut(
        gastoId=gastoId,
        estadoExtraccion="Emitida",
        mensaje=(
            "La extracción quedó registrada en la Propuesta del Gasto; "
            "el resultado se consulta en GET /gastos/{gastoId}."
        ),
        propuesta=propuesta,
    )


@router.post(
    "/{gastoId}/propuesta",
    response_model=PropuestaExtraccionOut,
    summary="Extraer el soporte y proponer convenio y rubro sin confirmar",
    responses=RESPUESTAS_ERROR,
)
async def proponer_imputacion(
    gastoId: UUID,
    request: Request,
    session: SesionDependencia,
    actor: Annotated[Actor, Depends(requiere_scope("gastos:propose"))],
    proveedor_llm: LLMDependencia,
) -> PropuestaExtraccionOut:
    return await _ejecutar_propuesta(
        gasto_id=gastoId,
        request=request,
        session=session,
        actor=actor,
        proveedor_llm=proveedor_llm,
    )


@router.post(
    "/{gastoId}/confirmacion",
    response_model=GastoConfirmadoOut,
    summary="Confirmar el gasto con confirmación humana",
    responses=RESPUESTAS_ERROR,
)
async def confirmar_gasto(
    gastoId: UUID,
    cuerpo: ConfirmacionCreate,
    request: Request,
    session: SesionDependencia,
    actor: Annotated[Actor, Depends(requiere_scope("gastos:write"))],
    idempotency_key: IdempotencyKey = None,
) -> GastoConfirmadoOut | JSONResponse:
    request_hash = hash_solicitud(cuerpo.model_dump(mode="json"))
    endpoint = f"POST {request.url.path}"
    guardada = await _revisar_idempotencia(
        request=request,
        session=session,
        actor=actor,
        clave=idempotency_key,
        endpoint=endpoint,
        request_hash=request_hash,
    )
    if guardada is not None:
        request.state.auditoria_resumen = None
        return _respuesta_guardada(guardada)

    resultado = await ConfirmarGasto(
        gastos=crear_repositorio_gastos(session),
        convenios=ConvenioEjecucionAdapter(session),
    ).ejecutar(
        organizacion_id=actor.organizacion_id,
        usuario_id=exigir_usuario(actor),
        gasto_id=gastoId,
        correccion=CorreccionConfirmacion(
            rubro_id=cuerpo.rubroId,
            convenio_id=cuerpo.convenioId,
            valor=cuerpo.valor,
            fecha_soporte=cuerpo.fechaSoporte,
            proveedor_nombre=cuerpo.proveedorNombre,
            proveedor_nit=cuerpo.proveedorNit,
            es_administrativo=cuerpo.esAdministrativo,
        ),
    )
    auditoria_id = nuevo_id()
    gasto = resultado.gasto
    convenio = resultado.convenio
    confirmado_at, confirmado_por = _confirmacion_de(gasto)
    saldo = _saldo(convenio, _rubro_confirmado(gasto))
    salida = GastoConfirmadoOut(
        gastoId=gasto.id,
        estado="Confirmado",
        convenioId=gasto.convenio_id,
        rubroId=_rubro_confirmado(gasto),
        valor=str(gasto.valor),
        fechaSoporte=gasto.fecha_soporte,
        saldoRubro=saldo,
        confirmadoAt=confirmado_at,
        confirmadoPor=confirmado_por,
        registroAuditoriaId=auditoria_id,
    )
    cambios: dict = {
        "estado": "Confirmado",
        "estadoAnterior": "Propuesto",
        "convenioId": str(gasto.convenio_id),
        "rubroId": str(gasto.rubro_id),
        "valor": str(gasto.valor),
        "fechaSoporte": gasto.fecha_soporte.isoformat(),
        "esAdministrativo": gasto.es_administrativo,
        "versionConvenio": convenio.version,
        "saldoRubroResultante": str(saldo.saldoDisponible),
    }
    if gasto.propuesta_id is not None:
        cambios["propuesta"] = await resumen_propuesta(
            session, actor.organizacion_id, gasto.propuesta_id
        )
    request.state.auditoria_resumen = {
        "id": auditoria_id,
        "accion": "confirmar_gasto",
        "entidad": "Gasto",
        "entidad_id": gasto.id,
        "cambios": cambios,
    }
    evento = resultado.evento
    await OutboxRepository(session).anexar(
        {
            "eventId": str(evento.event_id),
            "eventType": "GastoConfirmado",
            "eventVersion": 1,
            "occurredAt": evento.ocurrido_at.isoformat(),
            "aggregateType": "Gasto",
            "aggregateId": str(gasto.id),
            "organizacionId": str(actor.organizacion_id),
            "requestId": actor.request_id,
            "traceId": actor.trace_id,
            "payload": {
                "gastoId": str(gasto.id),
                "convenioId": str(gasto.convenio_id),
                "rubroId": str(gasto.rubro_id),
                "valor": str(gasto.valor),
                "fechaSoporte": gasto.fecha_soporte.isoformat(),
                "esAdministrativo": gasto.es_administrativo,
                "confirmadoPor": str(gasto.confirmado_por),
                "confirmadoAt": (
                    gasto.confirmado_at.isoformat()
                    if gasto.confirmado_at is not None
                    else None
                ),
                "versionConvenio": convenio.version,
                "saldoRubroResultante": str(saldo.saldoDisponible),
                "registroAuditoriaId": str(auditoria_id),
            },
        }
    )
    await _guardar_idempotencia(
        session=session,
        actor=actor,
        clave=idempotency_key,
        endpoint=endpoint,
        request_hash=request_hash,
        status_code=status.HTTP_200_OK,
        body=salida.model_dump(mode="json"),
    )
    return salida


@router.post(
    "/{gastoId}/anulacion",
    response_model=GastoAnuladoOut,
    summary="Anular un gasto confirmado con motivo",
    responses=RESPUESTAS_ERROR,
)
async def anular_gasto(
    gastoId: UUID,
    cuerpo: AnulacionCreate,
    request: Request,
    session: SesionDependencia,
    actor: Annotated[Actor, Depends(requiere_scope("gastos:write"))],
    idempotency_key: IdempotencyKey = None,
) -> GastoAnuladoOut | JSONResponse:
    request_hash = hash_solicitud(cuerpo.model_dump(mode="json"))
    endpoint = f"POST {request.url.path}"
    guardada = await _revisar_idempotencia(
        request=request,
        session=session,
        actor=actor,
        clave=idempotency_key,
        endpoint=endpoint,
        request_hash=request_hash,
    )
    if guardada is not None:
        request.state.auditoria_resumen = None
        return _respuesta_guardada(guardada)

    resultado = await AnularGasto(
        gastos=crear_repositorio_gastos(session),
        convenios=ConvenioEjecucionAdapter(session),
    ).ejecutar(
        organizacion_id=actor.organizacion_id,
        usuario_id=exigir_usuario(actor),
        gasto_id=gastoId,
        motivo=cuerpo.motivo,
    )
    auditoria_id = nuevo_id()
    gasto = resultado.gasto
    convenio = resultado.convenio
    motivo, anulado_at, anulado_por = _anulacion_de(gasto)
    saldo = _saldo(convenio, _rubro_confirmado(gasto))
    salida = GastoAnuladoOut(
        gastoId=gasto.id,
        estado="Anulado",
        motivoAnulacion=motivo,
        anuladoAt=anulado_at,
        anuladoPor=anulado_por,
        saldoRubro=saldo,
        registroAuditoriaId=auditoria_id,
    )
    request.state.auditoria_resumen = {
        "id": auditoria_id,
        "accion": "anular_gasto",
        "entidad": "Gasto",
        "entidad_id": gasto.id,
        "cambios": {
            "estado": "Anulado",
            "estadoAnterior": "Confirmado",
            "motivo": gasto.motivo_anulacion,
            "valor": str(gasto.valor),
            "rubroId": str(gasto.rubro_id),
            "versionConvenio": convenio.version,
            "saldoRubroResultante": str(saldo.saldoDisponible),
        },
    }
    await _guardar_idempotencia(
        session=session,
        actor=actor,
        clave=idempotency_key,
        endpoint=endpoint,
        request_hash=request_hash,
        status_code=status.HTTP_200_OK,
        body=salida.model_dump(mode="json"),
    )
    return salida
