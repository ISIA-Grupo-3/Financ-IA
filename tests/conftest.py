"""Configuración común de pruebas.

Las pruebas de humo corren en el host contra el PostgreSQL publicado por
docker-compose en localhost:5432. `TEST_DATABASE_URL` permite apuntar a otra
base; si no existe, se toma `DATABASE_URL` del `.env` local y se sustituye el
host `db` por `localhost`. No se versiona ninguna credencial.
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pytest_asyncio
from dotenv import dotenv_values
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from financia.api.app import create_app
from financia.shared.infrastructure.schema import (
    crear_esquema,
    crear_sessionmaker,
)

_RAIZ = Path(__file__).resolve().parents[1]


def _database_url_de_pruebas() -> str:
    explicita = os.environ.get("TEST_DATABASE_URL")
    if explicita:
        return explicita

    valores = dotenv_values(_RAIZ / ".env")
    url = valores.get("DATABASE_URL")
    if not url:
        raise RuntimeError(
            "Define TEST_DATABASE_URL o crea .env a partir de .env.example"
        )
    return url.replace("@db:", "@localhost:")


os.environ["DATABASE_URL"] = _database_url_de_pruebas()
os.environ.setdefault("FINANCIA_SERVICE_TOKEN", "test-service-token")
os.environ.setdefault("GEMINI_MODEL", "gemini-3.5-flash-lite")
os.environ.setdefault("LLM_MODE", "simulated")
os.environ.setdefault("EMBEDDING_MODE", "simulated")
os.environ.setdefault("EMBEDDING_MODEL", "gemini-embedding-001")
os.environ.setdefault("EMBEDDING_DIMENSIONS", "768")
os.environ.setdefault(
    "LLM_CACHE_DIR",
    str(Path(tempfile.gettempdir()) / "financia-llm-cache-tests"),
)
os.environ.setdefault(
    "LLM_EVIDENCE_PATH",
    str(Path(tempfile.gettempdir()) / "financia-llm-calls-tests.jsonl"),
)
os.environ.setdefault("LOG_LEVEL", "INFO")
os.environ.setdefault("RAG_UMBRAL", "0.75")


@pytest_asyncio.fixture
async def motor() -> AsyncEngine:
    """Motor de pruebas contra PostgreSQL real; crea el esquema si falta."""

    engine = create_async_engine(
        os.environ["DATABASE_URL"],
        pool_pre_ping=True,
        pool_size=2,
        max_overflow=2,
    )
    await crear_esquema(engine)
    try:
        yield engine
    finally:
        await engine.dispose()


@pytest_asyncio.fixture
async def fabrica_sesiones(motor: AsyncEngine):
    return crear_sessionmaker(motor)


@pytest_asyncio.fixture
async def app_api(motor: AsyncEngine):
    """Aplicación con el motor de pruebas; no se usa el lifespan real."""

    aplicacion = create_app()
    aplicacion.state.db_engine = motor
    aplicacion.state.sessionmaker = crear_sessionmaker(motor)
    return aplicacion


@pytest_asyncio.fixture
async def cliente_api(app_api):
    transport = ASGITransport(app=app_api)
    async with AsyncClient(
        transport=transport, base_url="http://test"
    ) as cliente:
        yield cliente
