"""Sondas de plataforma: vida del proceso y readiness de dependencias."""

from __future__ import annotations

from fastapi import APIRouter, Request

from financia.shared.domain.errors import DependenciaNoDisponibleError
from financia.shared.infrastructure.db import verificar_dependencias

router = APIRouter(tags=["Sistema"])


@router.get("/health", summary="Sonda de vida del proceso")
async def health() -> dict[str, str]:
    """Confirma que el proceso HTTP está vivo, sin tocar dependencias."""

    return {"estado": "ok"}


@router.get("/ready", summary="Disponibilidad de PostgreSQL y pgvector")
async def ready(request: Request) -> dict[str, str]:
    """Confirma que PostgreSQL responde y que pgvector está instalada."""

    engine = getattr(request.app.state, "db_engine", None)
    if engine is None:
        raise DependenciaNoDisponibleError(
            "El motor de base de datos no está inicializado."
        )

    estado = await verificar_dependencias(engine)
    if not estado.base_datos:
        raise DependenciaNoDisponibleError("PostgreSQL no responde.")
    if not estado.pgvector:
        raise DependenciaNoDisponibleError(
            "La extensión pgvector no está instalada."
        )

    return {"estado": "listo", "baseDatos": "ok", "pgvector": "ok"}
