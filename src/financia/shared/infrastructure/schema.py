"""Fábrica de sesiones y creación del esquema físico.

`create_all` se usa para el prototipo y las pruebas. Las migraciones formales
de Alembic (T005/T024) reutilizan exactamente estos modelos y sus restricciones.
"""

from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
)

from financia.shared.infrastructure.orm import Base


def crear_sessionmaker(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    """Sesiones con expiración desactivada para mapear agregados fuera del ORM."""

    return async_sessionmaker(engine, expire_on_commit=False, autoflush=False)


async def crear_esquema(engine: AsyncEngine) -> None:
    """Crea la extensión pgvector y todas las tablas de los seis contextos.

    Los módulos de modelos se importan aquí para registrar su metadata; así el
    script de seed y las pruebas no dependen del orden de importación.
    """

    # Importaciones locales: registran las tablas en Base.metadata.
    from financia.contexts.asesoria_normativa.infrastructure import (  # noqa: F401
        models as normativa_models,
    )
    from financia.contexts.asistencia_ia.infrastructure import (  # noqa: F401
        models as asistencia_models,
    )
    from financia.contexts.ejecucion_gastos.infrastructure import (  # noqa: F401
        models as ejecucion_models,
    )
    from financia.contexts.gestion_fondos.infrastructure import (  # noqa: F401
        models as fondos_models,
    )
    from financia.contexts.identidad_auditoria.infrastructure import (  # noqa: F401
        models as identidad_models,
    )
    from financia.contexts.rendicion_cuentas.infrastructure import (  # noqa: F401
        models as rendicion_models,
    )
    from financia.shared.infrastructure import models as shared_models  # noqa: F401

    async with engine.begin() as conexion:
        await conexion.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        for esquema in (
            "identidad",
            "fondos",
            "ejecucion",
            "asistencia",
            "normativa",
            "rendicion",
            "shared",
        ):
            await conexion.execute(
                text(f'CREATE SCHEMA IF NOT EXISTS "{esquema}"')
            )
        await conexion.run_sync(Base.metadata.create_all)


async def eliminar_esquema(engine: AsyncEngine) -> None:
    """Elimina las tablas creadas. Solo se usa en pruebas de integración."""

    async with engine.begin() as conexion:
        await conexion.run_sync(Base.metadata.drop_all)
