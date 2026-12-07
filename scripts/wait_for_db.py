"""Espera a que PostgreSQL y pgvector estén disponibles.

Uso:
    python scripts/wait_for_db.py [--timeout 60] [--interval 1]

Lee `DATABASE_URL` del entorno. No imprime credenciales.
"""

from __future__ import annotations

import argparse
import asyncio
import os
import sys

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine


async def _comprobar(database_url: str) -> bool:
    engine = create_async_engine(
        database_url,
        pool_pre_ping=True,
        connect_args={"timeout": 3},
    )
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
        return version is not None
    except Exception:
        return False
    finally:
        await engine.dispose()


async def esperar(timeout: int, interval: float) -> int:
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        print("DATABASE_URL no está definida.", file=sys.stderr)
        return 2

    intentos = max(1, int(timeout / interval))
    for intento in range(1, intentos + 1):
        if await _comprobar(database_url):
            print("PostgreSQL y pgvector disponibles.")
            return 0
        print(
            f"Esperando PostgreSQL/pgvector ({intento}/{intentos})...",
            flush=True,
        )
        await asyncio.sleep(interval)

    print("Tiempo de espera agotado para PostgreSQL/pgvector.", file=sys.stderr)
    return 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timeout", type=int, default=60)
    parser.add_argument("--interval", type=float, default=1.0)
    args = parser.parse_args()
    return asyncio.run(esperar(args.timeout, args.interval))


if __name__ == "__main__":
    raise SystemExit(main())
