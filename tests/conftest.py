"""Configuración común de pruebas.

Las pruebas de humo corren en el host contra el PostgreSQL publicado por
docker-compose en localhost:5432. `TEST_DATABASE_URL` permite apuntar a otra
base; si no existe, se toma `DATABASE_URL` del `.env` local y se sustituye el
host `db` por `localhost`. No se versiona ninguna credencial.
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import dotenv_values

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
os.environ.setdefault("GEMINI_MODEL", "gemini-2.5-flash")
os.environ.setdefault("LOG_LEVEL", "INFO")
os.environ.setdefault("RAG_UMBRAL", "0.75")
