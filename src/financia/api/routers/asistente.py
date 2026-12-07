"""Router del flujo del agente que solo propone (C8, RF-04/RF-05).

El endpoint ejecuta la máquina de estados explícita de
`contexts/asistencia_ia/application/flujo.py`: leer Soporte, extraer, proponer
imputación, verificar Saldo y pedir Confirmación humana. No confirma el Gasto
ni escribe el Saldo; la Confirmación sigue siendo una operación humana en
`POST /gastos/{gastoId}/confirmacion` (constitución III).
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request

from financia.api.composition import (
    AsistenciaConvenioAdapter,
    AsistenciaGastoAdapter,
    AsistenciaSaldoAdapter,
)
from financia.api.deps import (
    Actor,
    LLMDependencia,
    SesionDependencia,
    requiere_scope,
)
from financia.api.schemas.asistente import (
    FlujoAsistenteCreate,
    FlujoAsistenteOut,
    PasoFlujoOut,
)
from financia.api.schemas.common import RESPUESTAS_ERROR
from financia.api.schemas.convenios import SaldoRubroOut
from financia.api.serializers import propuesta_extraccion_out
from financia.contexts.asistencia_ia.application.extraer_soporte import (
    ExtraerSoporte,
)
from financia.contexts.asistencia_ia.application.flujo import (
    FlujoAsistente,
)
from financia.contexts.asistencia_ia.application.proponer_imputacion import (
    ProponerImputacion,
)
from financia.contexts.asistencia_ia.infrastructure.repositories import (
    PropuestaSqlAlchemyRepository,
)

router = APIRouter(prefix="/asistente", tags=["Asistencia IA"])


@router.post(
    "/flujo",
    response_model=FlujoAsistenteOut,
    summary="Ejecutar el flujo del agente que solo propone",
    responses=RESPUESTAS_ERROR,
)
async def ejecutar_flujo(
    cuerpo: FlujoAsistenteCreate,
    request: Request,
    session: SesionDependencia,
    actor: Annotated[
        Actor,
        Depends(requiere_scope("gastos:propose", "fondos:read")),
    ],
    proveedor_llm: LLMDependencia,
) -> FlujoAsistenteOut:
    gastos = AsistenciaGastoAdapter(session)
    resultado = await FlujoAsistente(
        gastos=gastos,
        extraer=ExtraerSoporte(proveedor_llm),
        proponer=ProponerImputacion(
            extraer=ExtraerSoporte(proveedor_llm),
            gastos=gastos,
            convenios=AsistenciaConvenioAdapter(session),
            propuestas=PropuestaSqlAlchemyRepository(session),
        ),
        saldos=AsistenciaSaldoAdapter(session),
    ).ejecutar(
        organizacion_id=actor.organizacion_id,
        gasto_id=cuerpo.gastoId,
    )

    if resultado.propuesta is not None:
        propuesta = resultado.propuesta
        request.state.auditoria_resumen = {
            "accion": "proponer_imputacion",
            "entidad": "PropuestaExtraccion",
            "entidad_id": propuesta.propuesta_id,
            "cambios": {
                "gastoId": str(propuesta.gasto_id),
                "modelo": propuesta.modelo,
                "versionPrompt": propuesta.version_prompt,
                "convenioPropuestoId": (
                    str(propuesta.convenio_id)
                    if propuesta.convenio_id is not None
                    else None
                ),
                "rubroPropuestoId": (
                    str(propuesta.rubro_id)
                    if propuesta.rubro_id is not None
                    else None
                ),
                "saldoResultante": (
                    f"{propuesta.saldo_resultante:.2f}"
                    if propuesta.saldo_resultante is not None
                    else None
                ),
                "flujoEstado": resultado.estado.value,
                "flujoId": str(resultado.flujo_id),
                "efectoContable": "ninguno",
            },
        }

    saldo = None
    if resultado.saldo is not None:
        saldo = SaldoRubroOut(
            convenioId=resultado.saldo.convenio_id,
            rubroId=resultado.saldo.rubro_id,
            codigo=resultado.saldo.codigo,
            nombre=resultado.saldo.nombre,
            tope=str(resultado.saldo.tope),
            ejecutado=str(resultado.saldo.ejecutado),
            saldoDisponible=str(resultado.saldo.saldo_disponible),
            ejecutadoAdministrativo=str(
                resultado.saldo.ejecutado_administrativo
            ),
            limiteAdministrativo=str(
                resultado.saldo.limite_administrativo
            ),
            vigenciaInicio=resultado.saldo.vigencia_inicio,
            vigenciaFin=resultado.saldo.vigencia_fin,
            version=resultado.saldo.version,
        )

    return FlujoAsistenteOut(
        flujoId=resultado.flujo_id,
        gastoId=resultado.gasto_id,
        estado=resultado.estado.value,
        pasos=[
            PasoFlujoOut(
                paso=paso.paso.value,
                estado=paso.estado.value,
                detalle=paso.detalle,
            )
            for paso in resultado.pasos
        ],
        propuesta=(
            propuesta_extraccion_out(resultado.propuesta)
            if resultado.propuesta is not None
            else None
        ),
        saldoRubro=saldo,
        requiereConfirmacionHumana=resultado.requiere_confirmacion_humana,
        codigo=resultado.codigo,
        mensaje=resultado.mensaje,
    )
