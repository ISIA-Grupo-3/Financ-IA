"""Sondas de plataforma: vida del proceso y readiness de dependencias."""

from __future__ import annotations

from fastapi import APIRouter, Request

from financia.shared.domain.errors import DependenciaNoDisponibleError
from financia.shared.infrastructure.db import verificar_dependencias

router = APIRouter(tags=["Sistema"])
router_api = APIRouter(tags=["Sistema"])


async def _verificar_dependencias(request: Request) -> None:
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


@router.get("/health", summary="Sonda de vida del proceso")
async def health() -> dict[str, str]:
    """Confirma que el proceso HTTP está vivo, sin tocar dependencias."""

    return {"estado": "ok"}


@router.get("/ready", summary="Disponibilidad de PostgreSQL y pgvector")
async def ready(request: Request) -> dict[str, str]:
    """Confirma que PostgreSQL responde y que pgvector está instalada."""

    await _verificar_dependencias(request)
    return {"estado": "listo", "baseDatos": "ok", "pgvector": "ok"}


@router_api.get("/salud", summary="Salud del proceso")
async def salud() -> dict[str, str]:
    """Alias compatible del contrato OpenAPI para la sonda de vida."""

    return {"estado": "ok"}


@router_api.get(
    "/listo", summary="Disponibilidad de base de datos y proveedor LLM"
)
async def listo(request: Request) -> dict[str, str]:
    """Alias compatible del contrato OpenAPI para las dependencias."""

    await _verificar_dependencias(request)
    proveedor = getattr(request.app.state, "llm_provider", None)
    return {
        "estado": "listo",
        "baseDatos": "ok",
        "llm": "ok" if proveedor is not None else "degradado",
    }
