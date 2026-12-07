"""Fábrica de la aplicación FastAPI del monolito modular."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from financia.api.errors import registrar_manejadores
from financia.api.middleware import RequestContextMiddleware
from financia.api.routers import salud
from financia.shared.infrastructure.config import get_settings
from financia.shared.infrastructure.db import cerrar_engine, crear_engine
from financia.shared.observability.logging import configurar_logging


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Crea y cierra el pool de PostgreSQL con el ciclo de vida del proceso."""

    settings = get_settings()
    app.state.settings = settings
    app.state.db_engine = crear_engine(settings.database_url)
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
    registrar_manejadores(app)
    app.include_router(salud.router)
    return app
