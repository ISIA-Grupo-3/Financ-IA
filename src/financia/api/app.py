"""Fábrica de la aplicación FastAPI del monolito modular."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from financia.api.errors import registrar_manejadores
from financia.api.middleware import (
    AuditoriaMiddleware,
    RequestContextMiddleware,
)
from financia.api.routers import (
    asistente,
    auditoria,
    convenios,
    donantes,
    gastos,
    informes,
    normativa,
    salud,
    soportes,
)
from financia.shared.infrastructure.config import get_settings
from financia.shared.infrastructure.db import cerrar_engine, crear_engine
from financia.shared.infrastructure.schema import crear_sessionmaker
from financia.shared.observability.logging import configurar_logging


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Crea y cierra el pool de PostgreSQL con el ciclo de vida del proceso."""

    settings = get_settings()
    app.state.settings = settings
    app.state.db_engine = crear_engine(settings.database_url)
    app.state.sessionmaker = crear_sessionmaker(app.state.db_engine)
    from financia.api.composition import (
        crear_embedding_provider,
        crear_generador_normativo,
        crear_llm_provider,
    )

    app.state.llm_provider = crear_llm_provider(settings)
    app.state.embedding_provider = crear_embedding_provider(settings)
    app.state.llm_normativo = crear_generador_normativo(settings)
    try:
        yield
    finally:
        await cerrar_engine(app.state.db_engine)


def create_app() -> FastAPI:
    """Construye la aplicación con logging, correlación y errores comunes."""

    settings = get_settings()
    configurar_logging(settings.log_level)

    app = FastAPI(
        title="FinancIA API",
        version="0.1.0",
        description=(
            "API del prototipo funcional de FinancIA (Entregable 2). "
            "Monolito modular por bounded context."
        ),
        lifespan=lifespan,
    )
    app.add_middleware(RequestContextMiddleware)
    app.add_middleware(AuditoriaMiddleware)
    registrar_manejadores(app)
    app.include_router(salud.router)
    app.include_router(salud.router_api, prefix="/api/v1")
    app.include_router(donantes.router, prefix="/api/v1")
    app.include_router(convenios.router, prefix="/api/v1")
    app.include_router(gastos.router, prefix="/api/v1")
    app.include_router(soportes.router, prefix="/api/v1")
    app.include_router(informes.router, prefix="/api/v1")
    app.include_router(informes.router_convenios, prefix="/api/v1")
    app.include_router(asistente.router, prefix="/api/v1")
    app.include_router(normativa.router, prefix="/api/v1")
    app.include_router(auditoria.router, prefix="/api/v1")
    return app
