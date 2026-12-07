"""Router de consultas normativas con RAG, citas y SinFundamento (US5)."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response
from fastapi.responses import StreamingResponse

from financia.api.deps import (
    Actor,
    EmbeddingDependencia,
    GeneradorNormativoDependencia,
    SesionDependencia,
    requiere_scope,
)
from financia.api.schemas.common import RESPUESTAS_ERROR
from financia.api.schemas.normativa import (
    ConsultaNormativaCreate,
    ConsultaNormativaOut,
)
from financia.api.serializers import consulta_normativa_out
from financia.contexts.asesoria_normativa.application.responder_consulta import (
    ResponderConsulta,
)
from financia.contexts.asesoria_normativa.infrastructure.rag_repository import (
    RagSqlAlchemyRepository,
)
from financia.contexts.asesoria_normativa.infrastructure.repositories import (
    ConsultaNormativaSqlAlchemyRepository,
)
from financia.shared.domain.errors import NoEncontradoError

router = APIRouter(prefix="/consultas-normativas", tags=["Normativa"])


def _cabeceras(resultado) -> dict[str, str]:  # type: ignore[no-untyped-def]
    return {
        "X-Latencia-Recuperacion-Ms": f"{resultado.latencia_recuperacion_ms:.2f}",
        "X-Latencia-Generacion-Ms": f"{resultado.latencia_generacion_ms:.2f}",
        "X-Recuperacion": "lexica" if resultado.degradado_lexico else "vectorial",
    }


def _sse(evento: str, datos: dict) -> str:
    return f"event: {evento}\ndata: {json.dumps(datos, ensure_ascii=False)}\n\n"


@router.post(
    "",
    response_model=ConsultaNormativaOut,
    summary="Responder una consulta normativa con RAG y citas verificables",
    responses=RESPUESTAS_ERROR,
)
async def consultar_normativa(
    payload: ConsultaNormativaCreate,
    request: Request,
    response: Response,
    session: SesionDependencia,
    actor: Annotated[Actor, Depends(requiere_scope("normativa:read"))],
    embeddings: EmbeddingDependencia,
    generador: GeneradorNormativoDependencia,
):
    resultado = await ResponderConsulta(
        recuperador=RagSqlAlchemyRepository(session),
        consultas=ConsultaNormativaSqlAlchemyRepository(session),
        embeddings=embeddings,
        llm=generador,
    ).ejecutar(
        organizacion_id=actor.organizacion_id,
        pregunta=payload.pregunta,
        usuario_id=actor.usuario_id,
    )
    consulta = resultado.consulta
    request.state.auditoria_resumen = {
        "accion": "consultar_normativa",
        "entidad": "ConsultaNormativa",
        "entidad_id": consulta.id,
        "cambios": {
            "estadoRespuesta": consulta.estado_respuesta.value,
            "mejorPuntaje": (
                str(consulta.mejor_puntaje)
                if consulta.mejor_puntaje is not None
                else None
            ),
            "citas": len(consulta.citas),
            "degradadoLexico": resultado.degradado_lexico,
        },
    }
    salida = consulta_normativa_out(consulta)
    cabeceras = _cabeceras(resultado)

    if payload.stream:
        async def eventos() -> AsyncIterator[str]:
            yield _sse(
                "etapa",
                {
                    "etapa": "recuperacion",
                    "latenciaMs": resultado.latencia_recuperacion_ms,
                    "degradadoLexico": resultado.degradado_lexico,
                },
            )
            yield _sse(
                "etapa",
                {
                    "etapa": "generacion",
                    "latenciaMs": resultado.latencia_generacion_ms,
                },
            )
            yield _sse("final", salida.model_dump(mode="json"))

        return StreamingResponse(
            eventos(), media_type="text/event-stream", headers=cabeceras
        )

    for clave, valor in cabeceras.items():
        response.headers[clave] = valor
    return salida


@router.get(
    "/{consultaId}",
    response_model=ConsultaNormativaOut,
    summary="Consultar una consulta normativa y sus citas",
    responses=RESPUESTAS_ERROR,
)
async def obtener_consulta_normativa(
    consultaId: UUID,
    session: SesionDependencia,
    actor: Annotated[Actor, Depends(requiere_scope("normativa:read"))],
) -> ConsultaNormativaOut:
    consulta = await ConsultaNormativaSqlAlchemyRepository(session).obtener(
        actor.organizacion_id, consultaId
    )
    if consulta is None:
        raise NoEncontradoError("No existe la consulta normativa.")
    return consulta_normativa_out(consulta)
