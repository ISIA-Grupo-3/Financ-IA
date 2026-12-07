"""Motor asíncrono de PostgreSQL y comprobación de disponibilidad."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine


@dataclass(frozen=True, slots=True)
class EstadoDependencias:
    """Resultado de la sonda de readiness de PostgreSQL."""

    base_datos: bool
    pgvector: bool

    @property
    def disponible(self) -> bool:
        return self.base_datos and self.pgvector


def crear_engine(database_url: str) -> AsyncEngine:
    """Crea el motor con pool acotado y ping defensivo."""

    return create_async_engine(
        database_url,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=5,
        pool_recycle=1800,
        connect_args={"timeout": 3},
    )


async def verificar_dependencias(engine: AsyncEngine) -> EstadoDependencias:
    """Comprueba conexión a PostgreSQL y presencia de la extensión vector.

    No propaga el error para no exponer la cadena de conexión en la respuesta
    ni en los logs; el llamador solo recibe los booleanos.
    """

    try:
        async with engine.connect() as conexion:
            await conexion.execute(text("SELECT 1"))
            version = (
                await conexion.execute(
                    text(
                        "SELECT extversion FROM pg_extension "
                        "WHERE extname = 'vector'"
                    )
                )
            ).scalar_one_or_none()
        return EstadoDependencias(base_datos=True, pgvector=version is not None)
    except Exception:
        return EstadoDependencias(base_datos=False, pgvector=False)


async def cerrar_engine(engine: AsyncEngine) -> None:
    await engine.dispose()
