"""Pruebas de humo del esqueleto ejecutable (NFR-05).

Requieren que el servicio `db` de docker-compose esté arriba y publique 5432.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from financia.main import app


@pytest.mark.nfr("NFR-05")
def test_nfr05_health_proceso_vivo() -> None:
    with TestClient(app) as cliente:
        respuesta = cliente.get("/health")

    assert respuesta.status_code == 200
    assert respuesta.json() == {"estado": "ok"}
    assert respuesta.headers.get("X-Request-ID")
    assert respuesta.headers.get("X-Trace-ID")


@pytest.mark.nfr("NFR-05")
def test_nfr05_ready_postgresql_y_pgvector() -> None:
    with TestClient(app) as cliente:
        respuesta = cliente.get("/ready")

    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.json() == {
        "estado": "listo",
        "baseDatos": "ok",
        "pgvector": "ok",
    }


@pytest.mark.nfr("NFR-05")
def test_nfr05_problem_details_en_ruta_inexistente() -> None:
    with TestClient(app) as cliente:
        respuesta = cliente.get("/ruta-inexistente")

    assert respuesta.status_code == 404
    assert respuesta.headers["content-type"].startswith(
        "application/problem+json"
    )
    cuerpo = respuesta.json()
    assert cuerpo["codigo"] == "NO_ENCONTRADO"
    assert cuerpo["status"] == 404
    assert cuerpo["request_id"]
    assert cuerpo["trace_id"]
