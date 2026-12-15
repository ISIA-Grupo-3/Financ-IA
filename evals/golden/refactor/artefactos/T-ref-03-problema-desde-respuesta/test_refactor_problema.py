"""Pruebas del refactor T-ref-03: contrato de problema_desde_respuesta."""

from __future__ import annotations

import httpx
from refactor_problema import problema_desde_respuesta


def _respuesta(status: int, content=None, json=None) -> httpx.Response:  # noqa: ANN001
    return httpx.Response(
        status,
        content=content,
        json=json,
        request=httpx.Request("GET", "http://api.test/api/v1/gastos"),
    )


def test_cuerpo_completo_se_conserva() -> None:
    problema = problema_desde_respuesta(
        _respuesta(
            409,
            json={
                "type": "https://x/sobre-ejecucion",
                "title": "SOBRE_EJECUCION",
                "status": 409,
                "detail": "El Rubro no tiene saldo",
                "instance": "/api/v1/gastos/1/confirmacion",
                "codigo": "SOBRE_EJECUCION",
                "request_id": "req-9",
                "trace_id": "trace-9",
            },
        )
    )
    assert problema["codigo"] == "SOBRE_EJECUCION"
    assert problema["request_id"] == "req-9"
    assert problema["instance"] == "/api/v1/gastos/1/confirmacion"


def test_cuerpo_no_json_usa_defaults() -> None:
    problema = problema_desde_respuesta(
        _respuesta(500, content=b"Internal Server Error")
    )
    assert problema["codigo"] == "ERROR_INTERNO"
    assert problema["status"] == 500
    assert problema["instance"] == "/api/v1/gastos"
    assert problema["request_id"] == "-"


def test_cuerpo_no_dict_usa_defaults() -> None:
    problema = problema_desde_respuesta(
        _respuesta(502, json=["no", "es", "dict"])
    )
    assert problema["codigo"] == "ERROR_INTERNO"
    assert problema["status"] == 502
    assert problema["detail"] == "La API rechazó la operación."
