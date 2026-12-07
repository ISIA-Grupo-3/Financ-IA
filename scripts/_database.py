"""Resolución de ``DATABASE_URL`` para scripts ejecutados en host o contenedor.

En Docker el host es ``db`` y debe conservarse. En el host de desarrollo ese
nombre no resuelve, así que se sustituye por ``localhost`` solo cuando el
nombre ``db`` no está disponible. No imprime credenciales.
"""

from __future__ import annotations

import os
import socket
from pathlib import Path

_RAIZ = Path(__file__).resolve().parents[1]


def _host_disponible(host: str) -> bool:
    try:
        socket.getaddrinfo(host, None)
    except OSError:
        return False
    return True


def database_url(archivo_env: Path | None = None) -> str:
    """Devuelve la URL de PostgreSQL, leyendo ``.env`` si no hay entorno."""

    url = os.environ.get("DATABASE_URL")
    if not url:
        from dotenv import dotenv_values

        valores = dotenv_values(archivo_env or (_RAIZ / ".env"))
        url = valores.get("DATABASE_URL")
    if not url:
        raise RuntimeError(
            "Define DATABASE_URL o crea .env a partir de .env.example"
        )
    if "@db:" in url and not _host_disponible("db"):
        return url.replace("@db:", "@localhost:")
    return url
